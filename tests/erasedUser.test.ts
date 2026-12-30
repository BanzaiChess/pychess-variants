/**
 * @jest-environment jsdom
 */
import { afterEach, describe, expect, test } from '@jest/globals';

import { displayUsername, userLink } from '../client/user';

describe('deleted accounts', () => {
    afterEach(() => {
        document.documentElement.lang = 'en';
    });

    test.each(['!erased-0123456789ab', '<erased>'])('%s is shown as a readable name', name => {
        expect(displayUsername(name)).toBe('Deleted user');
        document.documentElement.lang = 'it';
        expect(displayUsername(name)).toBe('Utente cancellato');
    });

    test('have no profile link', () => {
        expect(userLink('!erased-0123456789ab', 'x').sel).toBe('span');
        expect(userLink('alice', 'x').sel).toBe('a');
    });

    test('do not change the names of other players', () => {
        expect(displayUsername('alice')).toBe('alice');
        expect(displayUsername('erased')).toBe('erased');
    });
});
