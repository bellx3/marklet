import { sanitizeMermaidSvg } from './sanitize';
import { t } from '../i18n';

/**
 * Mermaid 지연 렌더.
 *
 * 구현 규칙 7개 (01_제품_결정서.md 11.1절 / 02 6-12절). 하나도 빼지 마라.
 *   1. mermaid 를 정적 import 하지 않는다. 반드시 동적 import() 로 별도 청크.
 *   2. 코드 블록을 먼저 그린다. 본문은 Mermaid 로딩과 무관하게 즉시 읽힌다.
 *   3. 문서에 mermaid 블록이 하나라도 있을 때만 청크를 로드한다.
 *   4. securityLevel: 'strict' 고정. 'loose' 로 바꾸지 마라 — 남이 만든 .md 를 여는 앱이다.
 *   5. 생성된 SVG 도 DOMPurify 를 통과시킨다.
 *   6. 로드 실패 · 문법 오류 · 5초 타임아웃 → 코드 블록을 그대로 두고 라벨만 바꾼다.
 *   7. SVG 는 표와 같은 취급 — 넘치면 가로 스크롤.
 */

/** 문서에 mermaid 코드펜스가 있는지 값싸게 판정. 없으면 청크를 아예 안 받는다. */
export function looksLikeMermaid(source: string): boolean {
    // ★ ~~~ 펜스도 mermaid 다. ``` 만 보면 ~~~mermaid 문서는 업그레이드 자체가 불리지 않는다.
    return /^[ \t]*(?:```|~~~)[ \t]*mermaid\b/im.test(source);
}

/** 한 블록당 상한. 넘으면 코드 블록으로 남긴다(제품 결정서 11.1의 5초 규칙). */
const RENDER_TIMEOUT_MS = 5000;

let mermaidApi: typeof import('mermaid').default | null = null;

/**
 * 실패한 시도의 횟수. **영구 차단이 아니라 한도다.**
 *
 * ★★ 예전에는 `loadFailed = true` 로 한 번 실패하면 영영 잠갔다. 그러면
 *   저메모리 기기에서 900KB 청크가 한 번 미끄러졌을 때 **앱을 다시 켜기 전까지
 *   모든 문서의 다이어그램이 죽는다.** 사용자는 코드 블록만 보고 고장으로 읽는다.
 *   원인이 일시적인 경우가 대부분이므로 다음 문서에서 다시 해 볼 값어치가 있다.
 *
 * ★ 그렇다고 무제한으로 다시 하지도 않는다. 정말 안 되는 기기에서 문서를 열 때마다
 *   900KB 를 다시 받으려 들면 그게 더 나쁘다. 몇 번 해 보고 그만둔다.
 */
let loadFailures = 0;
const MAX_LOAD_ATTEMPTS = 3;

/**
 * 마지막으로 initialize 에 넘긴 테마.
 *
 * ★★ 이게 없으면 **테마가 영영 고정된다.** mermaidApi 를 캐시해 두고 그대로 돌려주므로
 *   initialize 가 다시 불리지 않는다 — 라이트에서 켠 앱은 다크로 바꾸고 문서를 다시 열어도
 *   흰 배경 다이어그램을 그린다. 다크 화면에서는 글씨가 거의 안 보인다
 *   (2026-08-05 접근성 감사에서 대비 1.41:1 로 측정).
 *
 *   테마가 바뀌면 initialize 만 다시 부른다. 청크를 다시 받을 필요는 없다.
 */
let initializedDark: boolean | null = null;

/**
 * 청크를 받아 초기화한다. 두 번 불러도 청크는 한 번만 받는다.
 * ★ 실패를 던지지 않는다. null 을 돌려주고 호출자는 코드 블록을 그대로 둔다.
 */
async function ensureMermaid(): Promise<typeof import('mermaid').default | null> {
    const dark = isDark();

    if (mermaidApi) {
        if (initializedDark !== dark) {
            mermaidApi.initialize(mermaidConfig());
            initializedDark = dark;
        }
        return mermaidApi;
    }

    if (loadFailures >= MAX_LOAD_ATTEMPTS) return null;
    try {
        const mod = await import('mermaid');
        const api = mod.default;
        api.initialize(mermaidConfig());
        mermaidApi = api;
        initializedDark = dark;
        return api;
    } catch (err) {
        console.error('Mermaid 로드 실패:', err);
        loadFailures += 1;
        return null;
    }
}

function mermaidConfig() {
    const dark = isDark();
    return {
        startOnLoad: false, // ★ 우리가 직접 부른다. true 면 DOM 을 마음대로 훑는다
        securityLevel: 'strict' as const, // ★ 절대 'loose' 로 바꾸지 마라
        theme: (dark ? 'dark' : 'default') as 'dark' | 'default',
        /*
         * ★ 다크 테마의 간선 라벨만 손본다.
         *   mermaid 기본값은 글자 #cccccc 에 배경 #585858 이라 **4.43:1** 이다 —
         *   WCAG AA 본문 기준 4.5 에 근소하게 못 미친다(2026-08-05 실기기 실측).
         *   배경을 #4a4a4a 로 낮추면 5.52:1 이 되고, 본문 배경(#16181c)과도
         *   여전히 구분되어 라벨이 칩처럼 읽힌다.
         *
         * ★ 라이트 테마는 건드리지 않는다. 거기는 이미 통과한다.
         */
        ...(dark ? { themeVariables: { edgeLabelBackground: '#4a4a4a' } } : {}),
        fontFamily: 'inherit',
        // ★ htmlLabels: false — 라벨을 <foreignObject> 안 HTML 이 아니라 SVG <text> 로 그린다.
        //   기본값(true)이면 라벨이 DOMPurify 를 통과하지 못해 **도형만 남고 글자가 전부
        //   사라진다**(2026-08-03 실기기 실측: foreignObject 17개가 내용 없이 껍데기만 남음).
        //   원인은 DOMPurify 가 SVG 문자열을 HTML 파서로 읽어 SVG→XHTML 네임스페이스 전환이
        //   깨지는 것이다. 살균기를 더 여는 것보다 문제 자체를 없애는 쪽이 낫다 —
        //   이러면 우리 SVG 에 HTML 이 아예 섞이지 않는다.
        //   대가: 라벨 안에서 굵게/링크 같은 HTML 서식을 못 쓴다. 다이어그램에 필요 없다.
        htmlLabels: false,
        flowchart: { useMaxWidth: false, htmlLabels: false },
        sequence: { useMaxWidth: false },
        class: { useMaxWidth: false, htmlLabels: false },
    };
}

/** 로드 실패 횟수를 되돌린다. 테스트 전용. */
export function __resetMermaidLoadForTest(): void {
    mermaidApi = null;
    loadFailures = 0;
    initializedDark = null;
}

function isDark(): boolean {
    return document.documentElement.dataset.theme === 'dark';
}

function withTimeout<T>(p: Promise<T>, ms: number): Promise<T> {
    // ★ 이긴 쪽이 정해지면 타이머를 끈다. 안 끄면 다이어그램 하나마다 5초짜리 타이머가
    //   살아남아, 다이어그램이 많은 문서에서 쓸모없는 타이머가 수십 개 쌓인다.
    let timer: ReturnType<typeof setTimeout>;
    const 시한 = new Promise<T>((_, reject) => {
        timer = setTimeout(() => reject(new Error('timeout')), ms);
    });
    return Promise.race([p, 시한]).finally(() => clearTimeout(timer));
}

/**
 * 렌더가 끝난 컨테이너의 mermaid 블록을 SVG 로 바꾼다.
 * 호출 시점: renderProgressive 의 handle.complete 이후 (본문이 이미 읽히는 상태).
 * ★ 이 함수는 절대 throw 하지 않는다. 실패는 블록 단위로 흡수한다.
 */
export async function upgradeMermaidBlocks(container: HTMLElement): Promise<void> {
    const blocks = Array.from(
        container.querySelectorAll<HTMLElement>('.mermaid-block[data-mermaid-state="pending"]'),
    );
    if (blocks.length === 0) return;

    const api = await ensureMermaid();
    /*
     * ★★ 청크가 900KB 라 받는 동안 사용자가 다른 문서로 갈아탈 수 있다.
     *   그러면 이 블록들은 이미 DOM 에서 떨어져 나갔다 — 손댈 것이 없다.
     */
    if (blocks.every((b) => !container.contains(b))) return;

    if (!api) {
        for (const b of blocks) {
            if (container.contains(b)) fail(b, t.mermaid.loadFailed, b.dataset.mermaidSrc ?? '');
        }
        return;
    }

    let seq = 0;
    for (const block of blocks) {
        /*
         * ★★★ 문서를 갈아탔으면 여기서 멈춘다 (2026-08-06).
         *
         *   이 반복문은 블록마다 한 프레임씩 양보하며 몇 초씩 돈다. 그동안 사용자가
         *   다른 문서를 열면 renderProgressive 가 container 를 비우므로 이 블록들은
         *   **화면에 없는 노드**가 된다. 그런데 예전에는 그대로 끝까지 그렸다:
         *       실측 — 무거운 다이어그램 15개짜리 문서에서 갈아탄 뒤에도
         *              **3,416ms 를 더 돌며 14개를 떨어진 채로 그렸다.**
         *   그 시간은 전부 새 문서의 렌더와 메인 스레드를 다툰다. 사용자는 방금 연 문서가
         *   이유 없이 버벅이는 것으로 겪는다 — 폰이면 10초가 넘는다.
         *
         *   renderProgressive 에 cancel() 이 있고 뷰어가 `handle === current` 를 보는 것과
         *   같은 이유다. 여기만 그 그물 밖에 있었다.
         */
        if (!container.contains(block)) return;

        const src = block.dataset.mermaidSrc ?? '';
        block.dataset.mermaidState = 'working';
        const id = `mmd-${Date.now()}-${seq++}`;
        try {
            // ★ 1단계 — 그리기 전에 문법을 먼저 검사한다.
            //   suppressErrors:true 면 던지는 대신 false 를 돌려준다. 이렇게 하면
            //   ① 문법 오류와 렌더 중 크래시를 구분할 수 있고
            //   ② 실패 시 mermaid 가 DOM 에 임시 노드를 남기지 않는다.
            const parsed = await withTimeout(
                api.parse(src, { suppressErrors: true }),
                RENDER_TIMEOUT_MS,
            );
            if (!parsed) {
                fail(block, syntaxMessage(src), src);
                continue;
            }

            // 2단계 — 실제로 그린다. id 는 문서 안에서 유일해야 한다.
            const { svg } = await withTimeout(api.render(id, src), RENDER_TIMEOUT_MS);

            // ★ 그리는 동안에도 갈아탈 수 있다. 떨어진 노드에 손대지 않는다.
            //   (아래 finally 의 임시 노드 정리는 그대로 돈다.)
            if (!container.contains(block)) return;

            const holder = document.createElement('div');
            holder.className = 'mermaid-svg';
            // ★ mermaid 출력도 그대로 믿지 않는다. 단, 본문용 sanitize() 가 아니라
            //   SVG 전용 설정을 쓴다 — 본문용은 <style> 과 <foreignObject> 를 지워서
            //   다이어그램이 통째로 안 보이게 만든다(sanitize.ts 주석 참조).
            holder.innerHTML = sanitizeMermaidSvg(svg);

            // 표와 같은 취급: 넘치면 가로 스크롤 + 스크린 리더가 인지할 수 있게
            holder.tabIndex = 0;
            holder.setAttribute('role', 'img');
            holder.setAttribute('aria-label', mermaidAriaLabel(src));

            const pre = block.querySelector('pre');
            pre?.replaceWith(holder);
            const label = block.querySelector('.md-block-label');
            label?.remove();
            block.dataset.mermaidState = 'done';
        } catch (err) {
            // 어떤 이유든 결과는 같다 — 코드 블록을 그대로 둔다. 다만 이유는 알려 준다.
            const timedOut = err instanceof Error && err.message === 'timeout';
            fail(block, timedOut ? t.mermaid.tooSlow : t.mermaid.drawFailed(firstLine(err)), src);
        } finally {
            // mermaid 는 실패하면 임시 노드를 body 에 남길 수 있다. 매번 치운다.
            // 안 치우면 화면 어딘가에 깨진 도형이 떠 있거나 다음 렌더의 id 가 충돌한다.
            removeOrphan(id);
            removeOrphan(`d${id}`);
        }
        // 블록 사이에서 한 프레임 양보한다. 큰 다이어그램이 여러 개면 화면이 멈춘다.
        await new Promise((r) => setTimeout(r, 0));
    }
}

/**
 * mermaid 가 body 에 남긴 임시 노드만 지운다.
 *
 * ★★ document.getElementById(id) 를 그냥 쓰면 안 된다. 2026-08-03 에 이걸로 사고를 냈다.
 *   api.render(id, src) 가 돌려주는 SVG 문자열에는 **우리가 넘긴 그 id 가 그대로 들어 있다.**
 *   그 SVG 를 DOM 에 넣은 뒤 getElementById(id).remove() 를 부르면
 *   **방금 넣은 우리 다이어그램이 지워진다.** 상태는 'done' 인데 화면은 빈 채로 남는다.
 *
 *   mermaid 의 임시 노드는 body 의 '직계 자식'으로 붙으므로 거기만 노린다.
 */
function removeOrphan(id: string): void {
    for (const el of Array.from(document.body.children)) {
        if (el.id === id) el.remove();
    }
}

/**
 * 문법 검사에서 걸렸을 때의 안내.
 * 첫 줄의 다이어그램 종류를 보고 "우리가 모르는 종류"와 "문법 오류"를 구분해 준다.
 * AI 가 만든 문서는 최신 종류(예: block-beta)를 쓰는 경우가 있는데, 그건 사용자가
 * 고칠 수 있는 문제가 아니라 "이 앱이 아직 못 그리는 것"이라 말이 달라야 한다.
 */
function syntaxMessage(src: string): string {
    const kind = (src.trim().split(/[\s\n]/)[0] ?? '').replace(/[^a-zA-Z-]/g, '');
    if (kind && !KNOWN_KINDS.has(kind.toLowerCase())) {
        return t.mermaid.unsupported(kind);
    }
    return t.mermaid.syntaxError;
}

/** mermaid 11.16.0 이 아는 종류. 여기 없으면 "지원하지 않음"으로 안내한다. */
const KNOWN_KINDS = new Set([
    'graph',
    'flowchart',
    'sequencediagram',
    'classdiagram',
    'statediagram',
    'statediagram-v2',
    'erdiagram',
    'journey',
    'gantt',
    'pie',
    'quadrantchart',
    'requirementdiagram',
    'gitgraph',
    'c4context',
    'mindmap',
    'timeline',
    'zenuml',
    'sankey-beta',
    'xychart-beta',
    'block-beta',
    'packet-beta',
    'kanban',
    'architecture-beta',
    'radar-beta',
    'treemap-beta',
]);

/** 오류 메시지에서 사람이 읽을 만한 첫 줄만. 스택이나 장문을 화면에 쏟지 않는다. */
function firstLine(err: unknown): string {
    const raw = err instanceof Error ? err.message : String(err);
    const line = raw.split('\n').find((l) => l.trim()) ?? '알 수 없는 오류';
    return line.trim().slice(0, 80);
}

/**
 * 실패한 블록 처리.
 * ★ 코드 블록은 그대로 둔다. 원문이 보이는 것이 이 앱의 마지막 방어선이다(14-3절).
 */
function fail(block: HTMLElement, message: string, src: string): void {
    block.dataset.mermaidState = 'failed';
    const label = block.querySelector('.md-block-label');
    if (label) {
        label.textContent = message;
        label.classList.add('md-block-label--error');
    }
    // 스크린 리더가 "그림"이 아니라 "못 그린 코드"로 읽도록 표시를 남긴다.
    block.setAttribute('aria-label', t.mermaid.sourceBelow(message));
    /*
     * 진단용. 화면에는 안 보이지만 개발자가 adb logcat 으로 볼 수 있다.
     * ★ **원본 코드는 개발 빌드에서만 찍는다.** 릴리스에서도 warn 이 살아남게 바뀌었는데
     *   (vite.config.ts), 여기는 사용자 문서의 한 조각이다. 실패한 이유만 남기면 충분하다.
     */
    if (import.meta.env.DEV) console.warn('[mermaid]', message, '\n---\n', src.slice(0, 200));
    else console.warn('[mermaid]', message);
}

/** 스크린 리더용. 첫 줄(그래프 종류)만 읽어 준다. 없는 것보다 낫다. */
function mermaidAriaLabel(src: string): string {
    const first = src.trim().split('\n')[0]?.slice(0, 40) ?? '';
    /*
     * ★★ "탭하면 크게 보기" 를 여기에도 넣는다.
     *   화면에서는 CSS ::after 로 알려 주는데(markdown.css), **의사요소는 접근성 트리에
     *   올라가지 않는다.** 그래서 소리로 듣는 사람에게는 확대할 수 있다는 사실이
     *   아예 전달되지 않았다 — 다이어그램은 폰 화면보다 넓어서 확대가 거의 필수인데도.
     *   (2026-08-05 TalkBack 켜고 uiautomator 트리로 확인)
     */
    return `${t.mermaid.blockLabel}${first ? ` (${first})` : ''}, ${t.diagram.zoomHint}`;
}
