const platforms = new Set(['android', 'windows', 'linux'])
const selection = new URLSearchParams(location.search).get('platform')
const platform = platforms.has(selection) ? selection : ''
const catalogFile = platform ? `catalog-${platform}.json` : 'catalog.json'

async function loadApps() {
    const response = await fetch(new URL(catalogFile, import.meta.url), {
        signal: AbortSignal.timeout(20000),
    })
    if (!response.ok) throw new Error(`HTTP ${response.status}`)
    const catalog = await response.json()
    if (!Array.isArray(catalog.apps))
        throw new Error('Invalid catalog response')
    return catalog.apps
}

function element(tag, text) {
    const node = document.createElement(tag)
    if (text != null) node.textContent = text
    return node
}

function appCard(app) {
    const card = element('article')
    const name = app.name || app.package_name
    if (app.icon_url) {
        try {
            const url = new URL(app.icon_url)
            if (url.protocol === 'https:' && !url.username && !url.password) {
                const icon = element('img')
                icon.src = url.href
                icon.alt = ''
                icon.width = icon.height = 48
                icon.loading = 'lazy'
                icon.addEventListener('error', () => icon.remove())
                card.append(icon)
            }
        } catch {
            // An invalid icon URL should not hide the app.
        }
    }
    card.append(element('h3', name))
    const subtitle = [app.developer_name, app.version]
        .filter(Boolean)
        .join(' · ')
    if (subtitle) card.append(element('p', subtitle))
    if (app.short_description) card.append(element('p', app.short_description))
    card.append(element('code', app.package_name))
    return card
}

for (const link of document.querySelectorAll('[data-platform]')) {
    if (link.dataset.platform === platform) {
        link.setAttribute('aria-current', 'page')
    }
}
document.querySelector('#catalog-json').href = catalogFile
const search = document.querySelector('#search')
const status = document.querySelector('#status')
const list = document.querySelector('#apps')
status.textContent = 'Loading apps…'

try {
    const apps = (await loadApps()).sort((a, b) =>
        (a.name || a.package_name).localeCompare(b.name || b.package_name)
    )
    function render() {
        const query = search.value.trim().toLowerCase()
        const matches = apps.filter((app) =>
            [
                app.name,
                app.package_name,
                app.developer_name,
                app.short_description,
            ].some((value) => value?.toLowerCase().includes(query))
        )
        list.replaceChildren(...matches.map(appCard))
        status.textContent = matches.length
            ? `${matches.length} ${matches.length === 1 ? 'app' : 'apps'}`
            : apps.length
              ? 'No matching apps.'
              : 'No apps have been published yet.'
    }
    search.addEventListener('input', render)
    search.disabled = false
    render()
} catch (error) {
    console.error('Unable to load Luma Store catalog:', error)
    status.textContent =
        'Could not load the catalog. Please reload to try again.'
}
