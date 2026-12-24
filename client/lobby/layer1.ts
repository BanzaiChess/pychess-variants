import { VNode } from 'snabbdom';

import { LobbyController } from '../lobby';
import { sandboxPanel } from './sandbox';

export function variantPanels(_lobbyCtrl: LobbyController): VNode {
    return sandboxPanel();
}
