type PlayerName = [username: string, title: string];

// The server ignores shorter prefixes
const MIN_LETTERS = 3;

async function fetchNames(prefix: string): Promise<PlayerName[]> {
    const response = await fetch('/api/names?' + new URLSearchParams({ p: prefix }).toString());
    if (!response.ok) throw new Error(`Player search failed: ${response.status}`);
    return response.json();
}

/** Header search: suggests players while typing, Enter opens the one that matches. */
export function initPlayerSearch(
    form: HTMLFormElement,
    home: string,
    search = fetchNames,
    open = (url: string) => window.location.assign(url),
): void {
    const input = form.querySelector('#search-input') as HTMLInputElement;
    const result = form.querySelector('#ac-result') as HTMLElement;
    let latest = 0;

    const profile = (username: string) => `${home}/@/${encodeURIComponent(username)}`;

    function showMessage(text = '') {
        result.replaceChildren();
        if (!text) return;
        const box = document.createElement('p');
        box.className = 'box';
        box.setAttribute('role', 'status');
        box.textContent = text;
        result.append(box);
    }

    function showNames(names: PlayerName[]) {
        const list = document.createElement('ul');
        list.className = 'box';
        for (const [username, title] of names) {
            const link = document.createElement('a');
            link.className = 'user-link';
            link.href = profile(username);
            if (title) {
                const badge = document.createElement('player-title');
                badge.textContent = `${title} `;
                link.append(badge);
            }
            link.append(username);
            const item = document.createElement('li');
            item.append(link);
            list.append(item);
        }
        result.replaceChildren(list);
    }

    /** Shows the answer; returns nothing when a newer search has started meanwhile. */
    async function update(text: string): Promise<PlayerName[] | undefined> {
        const current = ++latest;
        const names = await search(text);
        if (current !== latest) return undefined;
        if (names.length) showNames(names);
        else showMessage(form.dataset.none);
        return names;
    }

    input.addEventListener('input', () => {
        const text = input.value.trim();
        if (text.length < MIN_LETTERS) {
            latest++;
            showMessage();
            return;
        }
        update(text).catch(err => console.warn('Player search failed.', err));
    });

    form.addEventListener('submit', async event => {
        event.preventDefault();
        const text = input.value.trim();
        if (text.length < MIN_LETTERS) {
            showMessage(text ? form.dataset.short : '');
            return;
        }
        try {
            const names = await update(text);
            if (!names) return;
            const exact = names.find(([username]) => username.toLowerCase() === text.toLowerCase());
            const match = exact ?? (names.length === 1 ? names[0] : undefined);
            if (match) open(profile(match[0]));
        } catch {
            open(profile(text));
        }
    });
}
