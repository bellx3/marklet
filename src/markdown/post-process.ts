import { getSettings } from '../services/settings';
import { t } from '../i18n';

/**
 * DOMPurify 가 <input> 을 지우기 전에 체크 상태를 <li> 클래스로 옮긴다.
 * ★ sanitize() 를 부르기 '전에' 문자열 단계에서 처리해야 한다.
 *   (실제 플러그인 출력으로 검증된 정규식이다. enabled:false/true 양쪽, 대문자 [X] 모두 동작)
 */
export function liftTaskCheckedState(html: string): string {
    return html.replace(
        /<li class="task-list-item([^"]*)"><label><input([^>]*\bchecked\b[^>]*)>/g,
        '<li class="task-list-item$1 checked"><label><input$2>',
    );
}

/**
 * 청크를 DOM 에 붙인 직후 호출.
 *
 * ★ 한 번의 스냅샷 순회로 처리한다(I-02). 예전에는 wrapTables·markMermaidBlocks·
 *   addCopyButtons·applyImagePolicy 가 각각 querySelectorAll 을 돌았고, addCopyButtons 는
 *   두 번 돌았다 — 분리 측정에서 이 단계가 청크당 2.6~2.7ms 였다.
 *   스냅샷을 먼저 찍어 두면 래핑 중 DOM 이 바뀌어도 수집은 그대로다.
 *   순서(표 래핑 → Mermaid 표시 → 복사 버튼 → 이미지 정책)는 예전과 같다.
 */
export function postProcessSection(section: HTMLElement): void {
    const elements = Array.from(section.querySelectorAll('table, pre, img'));
    const scrolls: HTMLElement[] = [];
    for (const el of elements) {
        if (el.tagName === 'TABLE') {
            const wrap = wrapTable(el as HTMLTableElement);
            if (wrap) scrolls.push(wrap);
            else if (el.parentElement?.classList.contains('table-scroll')) {
                scrolls.push(el.parentElement);
            }
        }
    }
    const pres = elements.filter((el) => el.tagName === 'PRE') as HTMLElement[];
    for (const pre of pres) {
        if (pre.querySelector('code.language-mermaid')) markMermaidPre(pre);
    }
    for (const pre of pres) {
        if (!pre.querySelector('code.language-mermaid')) wrapPreWithCopyButton(pre);
    }
    for (const scroll of scrolls) addTableCopyButton(scroll);
    for (const el of elements) {
        if (el.tagName === 'IMG') applyImagePolicyToImg(el as HTMLImageElement);
    }
}

/** 표를 붙여넣기용 탭 구분 텍스트로 바꾼다(헤더 포함, 행은 줄바꿈). */
export function tableToTsv(table: HTMLTableElement): string {
    return Array.from(table.querySelectorAll('tr'))
        .map((row) =>
            Array.from(row.querySelectorAll('th, td'))
                .map((cell) => (cell.textContent ?? '').trim())
                .join('\t'),
        )
        .join('\n');
}

/**
 * 클립보드에 글을 복사한다. navigator.clipboard 가 없거나 실패하면
 * textarea + execCommand 폴백(desktop/main.ts 의 선택 복사와 같은 방법)을 쓴다.
 */
export async function copyText(text: string): Promise<boolean> {
    try {
        if (navigator.clipboard?.writeText) {
            await navigator.clipboard.writeText(text);
            return true;
        }
    } catch {
        // 폴백으로 떨어진다
    }
    try {
        const ta = document.createElement('textarea');
        ta.value = text;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        const ok = document.execCommand('copy');
        ta.remove();
        return ok;
    } catch {
        return false;
    }
}

function makeCopyButton(ariaLabel: string, getText: () => string): HTMLButtonElement {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'md-copy-btn';
    btn.textContent = t.content.copy;
    btn.setAttribute('aria-label', ariaLabel);
    btn.addEventListener('click', () => {
        void copyText(getText()).then((ok) => {
            if (!ok) return;
            btn.textContent = t.content.copied;
            window.setTimeout(() => {
                btn.textContent = t.content.copy;
            }, 1500);
        });
    });
    return btn;
}

/**
 * 코드 블록과 표에 복사 버튼을 붙인다. 버튼은 스크롤 컨테이너(pre·.table-scroll)
 * 바깥 래퍼(.code-block·.table-block)에 두어 가로 스크롤에 딸려가지 않는다.
 * Mermaid 블록은 다이어그램으로 바뀔 수 있어 건드리지 않는다.
 */
function wrapPreWithCopyButton(pre: HTMLElement): void {
    if (pre.closest('.mermaid-block')) return;
    if (pre.parentElement?.classList.contains('code-block')) return;
    const wrap = document.createElement('div');
    wrap.className = 'code-block';
    pre.replaceWith(wrap);
    wrap.appendChild(pre);
    wrap.appendChild(
        makeCopyButton(t.content.copyCode, () => pre.querySelector('code')?.textContent ?? ''),
    );
}

function addTableCopyButton(scroll: HTMLElement): void {
    if (scroll.parentElement?.classList.contains('table-block')) return;
    const table = scroll.querySelector('table');
    if (!table) return;
    const wrap = document.createElement('div');
    wrap.className = 'table-block';
    scroll.replaceWith(wrap);
    wrap.appendChild(scroll);
    wrap.appendChild(makeCopyButton(t.content.copyTable, () => tableToTsv(table)));
}

export function addCopyButtons(section: HTMLElement): void {
    for (const pre of Array.from(section.querySelectorAll('pre'))) {
        wrapPreWithCopyButton(pre);
    }
    for (const scroll of Array.from(section.querySelectorAll('.table-scroll'))) {
        addTableCopyButton(scroll as HTMLElement);
    }
}

/**
 * 표를 가로 스크롤 컨테이너로 감싼다.
 * markdown-it 출력에는 래퍼가 없다. 모바일에서 표가 화면을 밀어내는 게 흔한 사고다.
 * 경쟁 앱 한국어 리뷰에서 실제로 지적된 문제이기도 하다
 * ("가로로 긴 표의 오른쪽 열을 볼 수가 없어서").
 */
/** 표 하나를 .table-scroll 로 감싼다. 이미 감싸져 있으면 null 을 돌려준다. */
function wrapTable(table: HTMLTableElement): HTMLElement | null {
    if (table.parentElement?.classList.contains('table-scroll')) return null;
    const wrap = document.createElement('div');
    wrap.className = 'table-scroll';
    // 키보드/스크린 리더로도 스크롤할 수 있게 한다(10-3절).
    wrap.tabIndex = 0;
    wrap.setAttribute('role', 'region');
    wrap.setAttribute('aria-label', t.content.tableScrollable);
    table.replaceWith(wrap);
    wrap.appendChild(table);
    return wrap;
}

export function wrapTables(section: HTMLElement): void {
    for (const table of Array.from(section.querySelectorAll('table'))) {
        wrapTable(table as HTMLTableElement);
    }
}

/**
 * Mermaid 코드 블록에 표시를 남긴다. ★ 여기서 그리지 않는다.
 *
 * 렌더 1단계: 다이어그램은 일단 '코드 블록'으로 보인다. 본문은 Mermaid 로딩과 무관하게
 * 즉시 읽을 수 있어야 한다. 실제 SVG 교체는 6-12절 upgradeMermaidBlocks() 가
 * 청크가 전부 붙은 뒤에 따로 한다.
 *
 * 여기서 하는 일은 두 가지뿐이다.
 *   ① 나중에 찾을 수 있게 래퍼를 씌우고 data-mermaid-src 에 원본 소스를 담는다
 *      (DOM 의 textContent 를 다시 읽으면 하이라이트가 넣은 태그 때문에 소스가 망가진다)
 *   ② 사람이 보기에 "깨진 코드"가 아니라 "아직 안 그려진 그림"으로 읽히게 라벨을 붙인다
 */
function markMermaidPre(pre: HTMLElement): void {
    if (pre.parentElement?.classList.contains('mermaid-block')) return;
    const code = pre.querySelector('code.language-mermaid');
    if (!code) return;

    const wrap = document.createElement('div');
    wrap.className = 'mermaid-block';
    // textContent 는 하이라이트 태그를 벗겨낸 순수 소스다. 이걸 보관한다.
    wrap.dataset.mermaidSrc = code.textContent ?? '';
    wrap.dataset.mermaidState = 'pending';

    const label = document.createElement('div');
    label.className = 'md-block-label';
    label.textContent = t.mermaid.blockLabel;

    pre.replaceWith(wrap);
    wrap.append(label, pre);
}

export function markMermaidBlocks(section: HTMLElement): void {
    for (const code of Array.from(section.querySelectorAll('pre > code.language-mermaid'))) {
        markMermaidPre(code.parentElement as HTMLElement);
    }
}

/**
 * 원격 이미지 정책. 기본은 '불러오지 않음'이다.
 * 문서를 여는 것만으로 외부 서버에 요청이 나가면 안 된다 — 사생활 문제다.
 * 끈 상태에서는 src 를 떼고 탭하면 그때 불러오는 자리표시자로 바꾼다.
 */
function applyImagePolicyToImg(img: HTMLImageElement): void {
    if (getSettings().remoteImages) return;
    const src = img.getAttribute('src') ?? '';
    if (!/^https?:/i.test(src)) return;

    const alt = img.getAttribute('alt') || t.content.image;
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'md-image-placeholder';
    btn.textContent = t.content.loadRemoteImage(alt);
    btn.setAttribute('aria-label', t.content.loadRemoteImageLabel(alt));
    btn.addEventListener(
        'click',
        () => {
            img.setAttribute('src', src);
            btn.replaceWith(img);
        },
        { once: true },
    );

    img.removeAttribute('src');
    img.replaceWith(btn);
}

export function applyImagePolicy(section: HTMLElement): void {
    if (getSettings().remoteImages) return;
    for (const img of Array.from(section.querySelectorAll('img'))) {
        applyImagePolicyToImg(img as HTMLImageElement);
    }
}
