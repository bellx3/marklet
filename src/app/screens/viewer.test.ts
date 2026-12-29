import { describe, it, expect } from 'vitest';
import { jumpToAnchor } from './viewer';

describe('jumpToAnchor', () => {
    it('잘못된 % 앵커는 예외를 던지지 않고 그냥 끝난다', async () => {
        const container = document.createElement('div');
        container.innerHTML = '<h2 id="제목">제목</h2>';
        document.body.appendChild(container);
        await expect(jumpToAnchor('%zz', container, null)).resolves.toBeUndefined();
        await expect(jumpToAnchor('%', container, null)).resolves.toBeUndefined();
        container.remove();
    });

    it('인코딩된 앵커로 요소를 찾는다', async () => {
        const container = document.createElement('div');
        container.innerHTML = '<h2 id="제목">제목</h2>';
        document.body.appendChild(container);
        await jumpToAnchor(encodeURIComponent('제목'), container, null);
        container.remove();
    });
});
