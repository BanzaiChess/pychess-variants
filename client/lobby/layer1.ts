import { h, VNode } from 'snabbdom';

import { LobbyController } from '../lobby';
import { layer2chess } from './layer2chess';

export function variantPanels(lobbyCtrl: LobbyController): VNode {
    return h('div#panel-container.panel-container', {
        hook: { insert: () => layer2chess(lobbyCtrl, 'panel-container', false) },
    });
}
