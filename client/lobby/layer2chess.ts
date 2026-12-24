import { h } from 'snabbdom';

import { _ } from '../i18n';
import { LobbyController } from '../lobby';
import { patch } from '../document';
import { SITE_VARIANTS, VARIANTS } from '../variants';
import { goBackToLayer1, variantBoard } from './util';
import { layer3variant } from './layer3';

export function layer2chess(lobbyCtrl: LobbyController, containerId: string, showBack: boolean = true): void {
    const banzai = VARIANTS['banzai'];
    const infoItems = [h('h4', 'Banzai'), variantBoard(banzai, banzai.startFen)];

    if (showBack) {
        infoItems.push(
            h(
                'h5#chessl2back',
                {
                    class: { icon: true, 'icon-reply': true },
                    on: { click: () => goBackToLayer1(lobbyCtrl, 'layer2chesscont') },
                },
                _('Go Back'),
            ),
        );
    }

    const tiles = SITE_VARIANTS.map(name => {
        const variant = VARIANTS[name];
        return h('button.layer-2-category', { on: { click: () => layer3variant('layer2chesscont', lobbyCtrl, name) } }, [
            h('div.variant-title-l2', [
                h('div.icon', { attrs: { 'data-icon': variant.icon() } }),
                h('h3', name === 'chess' ? {} : { style: { textTransform: 'none' } }, variant.displayName()),
                variant.chess960 ? h('div.icon', { attrs: { 'data-icon': 'V' } }) : '',
            ]),
        ]);
    });

    const layer2cont = h('div#layer2chesscont.layer-2-container.fairy-grid', [
        h('button.layer-2-category generic-variant-info.generic-fairy', [h('div.layer-two-category-info', infoItems)]),
        h('div.button-grid', tiles),
    ]);

    const container = document.getElementById(containerId) as HTMLElement;
    if (container) patch(container, layer2cont);
}
