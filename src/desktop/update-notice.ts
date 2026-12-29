import { t } from '../i18n';

/**
 * 새 버전 알림 — 화면 우하단에 붙는 버튼 하나.
 *
 * ★ 토스트와 다르다: 토스트는 자동으로 사라지지만 이 알림은 클릭할 때까지 남는다.
 *   클릭하면 브라우저에서 릴리즈 페이지를 열고 알림을 지운다.
 *   다운로드·설치는 하지 않는다 — 사용자가 브라우저에서 직접 받는다.
 */
export function showUpdateNotice(
    latest: string,
    url: string,
    open: (url: string) => void,
): void {
    let el = document.querySelector<HTMLButtonElement>('#update-notice');
    if (!el) {
        el = document.createElement('button');
        el.id = 'update-notice';
        el.type = 'button';
        document.body.appendChild(el);
    }
    el.textContent = t.update.available(latest);
    el.onclick = () => {
        open(url);
        el?.remove();
    };
}
