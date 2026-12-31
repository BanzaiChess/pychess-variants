import { beforeEach, describe, expect, jest, test } from '@jest/globals';

import { initPlayerSearch } from '../client/playerSearch';

type Names = [string, string][];

const open = jest.fn<(url: string) => void>();
const settle = async () => {
    for (let i = 0; i < 10; i++) await Promise.resolve();
};

function setup(answer: (prefix: string) => Promise<Names>) {
    document.body.innerHTML = `
        <form class="search-bar" data-none="No player found" data-short="At least 3 letters">
            <input id="search-input" type="text">
            <div id="ac-result"></div>
        </form>`;
    const asked: string[] = [];
    initPlayerSearch(
        document.querySelector('.search-bar') as HTMLFormElement,
        '',
        prefix => {
            asked.push(prefix);
            return answer(prefix);
        },
        open,
    );
    const input = document.querySelector('#search-input') as HTMLInputElement;
    const result = document.querySelector('#ac-result') as HTMLElement;
    return {
        asked,
        result,
        links: () => Array.from(result.querySelectorAll('a')).map(a => a.getAttribute('href')),
        type: async (text: string) => {
            input.value = text;
            input.dispatchEvent(new Event('input', { bubbles: true }));
            await settle();
        },
        enter: async () => {
            const event = new Event('submit', { cancelable: true, bubbles: true });
            input.form!.dispatchEvent(event);
            await settle();
            return event.defaultPrevented;
        },
    };
}

beforeEach(() => open.mockClear());

describe('header player search', () => {
    test('suggests from the third letter', async () => {
        const s = setup(async () => [['Apolivido', 'GM']]);
        await s.type('ap');
        expect(s.asked).toEqual([]);
        await s.type(' apo ');
        expect(s.asked).toEqual(['apo']);
        expect(s.links()).toEqual(['/@/Apolivido']);
        expect(s.result.textContent).toBe('GM Apolivido');
    });

    test('Enter opens the exact name whatever the capitals, even among several', async () => {
        const s = setup(async () => [
            ['ANNA', ''],
            ['Annabel', ''],
        ]);
        await s.type('anna');
        expect(await s.enter()).toBe(true);
        expect(open).toHaveBeenCalledWith('/@/ANNA');
    });

    test('Enter opens the only match of an incomplete name', async () => {
        const s = setup(async () => [['Apolivido', '']]);
        await s.type('apo');
        await s.enter();
        expect(open).toHaveBeenCalledWith('/@/Apolivido');
    });

    test('Enter keeps the list when several names match', async () => {
        const s = setup(async () => [
            ['Anna1', ''],
            ['Anna2', ''],
        ]);
        await s.type('anna');
        await s.enter();
        expect(open).not.toHaveBeenCalled();
        expect(s.links()).toEqual(['/@/Anna1', '/@/Anna2']);
    });

    test('says when nobody is found or the text is too short', async () => {
        const s = setup(async () => []);
        await s.type('banzai');
        expect(s.result.textContent).toBe('No player found');
        await s.enter();
        expect(open).not.toHaveBeenCalled();
        await s.type('ba');
        expect(s.result.textContent).toBe('');
        await s.enter();
        expect(s.result.textContent).toBe('At least 3 letters');
        await s.type('');
        await s.enter();
        expect(s.result.textContent).toBe('');
    });

    test('a late answer does not replace a newer one', async () => {
        const waiting: Record<string, (names: Names) => void> = {};
        const s = setup(prefix => new Promise(resolve => (waiting[prefix] = resolve)));
        await s.type('ann');
        await s.type('bob');
        waiting.bob([['Bob', '']]);
        await settle();
        waiting.ann([['Anna', '']]);
        await settle();
        expect(s.links()).toEqual(['/@/Bob']);
    });

    test('Enter still opens the typed name if the search is unavailable', async () => {
        const s = setup(async () => {
            throw new Error('429');
        });
        await s.type('Apolivido');
        await s.enter();
        expect(open).toHaveBeenCalledWith('/@/Apolivido');
    });
});
