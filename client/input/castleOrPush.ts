import { _ } from '@/i18n';

// Banzai / Zero Gravity in Chess960: "king onto own rook" can be castling or a push.
export function askCastleOrPush(
    container: HTMLElement,
    choose: (suffix: '' | 's') => void,
    cancel: () => void,
): void {
    container.querySelector('.castle-or-push')?.remove();
    const overlay = document.createElement('div');
    overlay.className = 'castle-or-push';
    overlay.style.cssText =
        'position:absolute;inset:0;z-index:200;display:flex;gap:12px;align-items:center;justify-content:center;background:rgba(0,0,0,.45)';
    const close = (then: () => void) => (e: Event) => {
        e.stopPropagation();
        overlay.remove();
        then();
    };
    // Keep the board underneath from reacting to the same touch or click
    for (const type of ['mousedown', 'touchstart', 'contextmenu']) overlay.addEventListener(type, e => e.stopPropagation());
    overlay.addEventListener('click', close(cancel));
    const options: [string, '' | 's'][] = [
        [_('Castle'), ''],
        [_('Push'), 's'],
    ];
    for (const [label, suffix] of options) {
        const button = document.createElement('button');
        button.type = 'button';
        button.textContent = label;
        button.style.cssText = 'padding:14px 22px;font-size:1.2em;cursor:pointer';
        button.addEventListener('click', close(() => choose(suffix)));
        overlay.appendChild(button);
    }
    container.appendChild(overlay);
}
