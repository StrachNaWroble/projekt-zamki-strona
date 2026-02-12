
// State
let allCastles = [];
let currentFilter = {
    continent: 'Europa',
    country: null,
    region: null
};

// Map initialization
const map = L.map('map').setView([52.0693, 19.4803], 6); // Poland center
L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
    subdomains: 'abcd',
    maxZoom: 19
}).addTo(map);

const markersLayer = L.layerGroup().addTo(map);

// DOM Elements
const crumbsContainer = document.getElementById('breadcrumbs');
const listContainer = document.getElementById('castles-list');
const titleEl = document.getElementById('current-view-title');
const countEl = document.getElementById('castles-count');

// Fetch Data
async function initApp() {
    try {
        const response = await fetch('data/castles.json');
        if (!response.ok) throw new Error('Błąd pobierania danych');
        allCastles = await response.json();

        // Start view
        renderRoot();
    } catch (err) {
        console.error(err);
        listContainer.innerHTML = `<div style="padding:20px; color:red">Nie udało się załadować danych o zamkach. Upewnij się, że plik data/castles.json istnieje.</div>`;
    }
}

// Navigation Logic
function goBack() {
    // 1. If in Detail View, go back to Region (or Country if no region)
    const detailSection = document.getElementById('castle-detail-section');
    if (detailSection.style.display !== 'none') {
        exitDetailView();
        return;
    }

    // 2. If in map/list view, go up one level
    if (currentFilter.region) {
        // Region -> Country
        selectCountry(currentFilter.country);
    } else if (currentFilter.country) {
        // Country -> Continent (Root)
        renderRoot();
    }
}

function exitDetailView() {
    document.getElementById('map-section').style.display = 'grid';
    document.getElementById('castle-detail-section').style.display = 'none';
    document.querySelector('.controls-bar').style.display = 'flex';
    document.getElementById('breadcrumbs').style.display = 'block';

    // Restore the correct view
    if (currentFilter.region) {
        selectRegion(currentFilter.region);
    } else if (currentFilter.country) {
        selectCountry(currentFilter.country);
    } else {
        renderRoot();
    }
}

function updateBackButton() {
    const btn = document.getElementById('main-back-btn');
    if (!btn) return;

    // Show button if we are NOT at root (country selected) OR if in detail view (handled by its own button usually, but maybe unify?)
    // The detail view has its own button, so this is mainly for the list view.
    if (currentFilter.country) {
        btn.style.display = 'inline-block';
    } else {
        btn.style.display = 'none';
    }
}

function renderRoot() {
    currentFilter = { continent: 'Europa', country: null, region: null };
    updateBreadcrumbs();
    updateBackButton();

    // Get unique countries
    const countries = [...new Set(allCastles.map(c => c.country))];

    titleEl.innerText = "Wybierz Kraj";
    countEl.innerText = `${countries.length} krajów`;

    renderCategoriesList(countries, 'country');
    updateMapForCastles(allCastles); // Show all on map
}

function selectCountry(country) {
    currentFilter.country = country;
    currentFilter.region = null;
    updateBreadcrumbs();
    updateBackButton();

    // Get unique regions for country
    const regions = [...new Set(allCastles.filter(c => c.country === country).map(c => c.region))];

    titleEl.innerText = `Zamki w: ${country}`;
    countEl.innerText = `${regions.length} regionów`;

    renderCategoriesList(regions, 'region');

    // Filter map
    const countryCastles = allCastles.filter(c => c.country === country);
    updateMapForCastles(countryCastles);
}

function selectRegion(region) {
    currentFilter.region = region;
    updateBreadcrumbs();
    updateBackButton();

    const regionCastles = allCastles.filter(c =>
        c.country === currentFilter.country &&
        c.region === region
    );

    titleEl.innerText = `Zamki: ${region} (${currentFilter.country})`;
    countEl.innerText = `${regionCastles.length} obiektów`;

    renderCastleCards(regionCastles);
    updateMapForCastles(regionCastles);
}

// Rendering
function renderCategoriesList(items, type) {
    listContainer.innerHTML = '';

    items.forEach(item => {
        const card = document.createElement('div');
        card.className = 'castle-card';
        card.style.cursor = 'pointer';
        card.innerHTML = `
            <div class="card-body" style="align-items:center; justify-content:center; text-align:center; min-height:150px">
                <i class="fa-solid ${type === 'country' ? 'fa-flag' : 'fa-map-location-dot'}" style="font-size: 3rem; color: var(--accent); margin-bottom: 20px;"></i>
                <h3 class="card-title" style="font-size:1.5rem">${capitalize(item)}</h3>
                <p class="card-info">Przejdź do ${type === 'country' ? 'regionów' : 'zamków'}</p>
            </div>
        `;
        card.onclick = () => {
            if (type === 'country') selectCountry(item);
            else selectRegion(item);
        };
        listContainer.appendChild(card);
    });
}

function renderCastleCards(castles) {
    listContainer.innerHTML = '';

    castles.forEach(castle => {
        const div = document.createElement('div');
        div.className = 'castle-card';
        // Placeholder image if necessary, dynamic later
        const imgUrl = 'https://images.unsplash.com/photo-1599577786435-08e08d1326c9?w=600&auto=format&fit=crop&q=60';

        div.innerHTML = `
            <div class="card-img" style="background-image: url('${imgUrl}')"></div>
            <div class="card-body">
                <span class="card-category">${castle.city}</span>
                <h3 class="card-title">${castle.name}</h3>
                <div class="card-info">
                   ${castle.description ? castle.description.substring(0, 100) + '...' : 'Brak opisu.'}
                </div>
                <div class="card-actions">
                    <button class="btn-icon" onclick="focusOnMap(${castle.location.lat}, ${castle.location.lng})" title="Pokaż na mapie">
                        <i class="fa-solid fa-location-crosshairs"></i>
                    </button>
                    ${castle.link ? `<a href="${castle.link}" target="_blank" class="btn-icon" title="Więcej info"><i class="fa-solid fa-arrow-up-right-from-square"></i></a>` : ''}
                </div>
            </div>
        `;
        listContainer.appendChild(div);
    });
}

function updateBreadcrumbs() {
    let html = `<span class="crumb" onclick="renderRoot()">Europa</span>`;

    if (currentFilter.country) {
        html += `<span class="crumb" onclick="selectCountry('${currentFilter.country}')">${currentFilter.country}</span>`;
    }

    if (currentFilter.region) {
        html += `<span class="crumb active">${currentFilter.region}</span>`;
    }

    crumbsContainer.innerHTML = html;
}

function updateMapForCastles(castles) {
    markersLayer.clearLayers();
    const bounds = L.latLngBounds();
    let hasValidCoords = false;

    castles.forEach(c => {
        if (c.location.lat && c.location.lng) {
            const marker = L.marker([c.location.lat, c.location.lng])
                .bindPopup(`<b>${c.name}</b><br>${c.city}`);
            markersLayer.addLayer(marker);
            bounds.extend([c.location.lat, c.location.lng]);
            hasValidCoords = true;
        }
    });

    if (hasValidCoords) {
        map.fitBounds(bounds, { padding: [50, 50] });
    }
}

// Helpers
window.focusOnMap = (lat, lng) => {
    map.flyTo([lat, lng], 13, {
        duration: 2
    });
    document.getElementById('map-section').scrollIntoView({ behavior: 'smooth' });
};

function capitalize(s) {
    return s && s[0].toUpperCase() + s.slice(1);
}

// Init
document.addEventListener('DOMContentLoaded', () => {
    initApp();
    setupNavigation();
});

function setupNavigation() {
    // Nav links
    document.querySelectorAll('a[data-action="reset"]').forEach(el => {
        el.addEventListener('click', (e) => {
            e.preventDefault();
            renderRoot();
            showMapLayer();
        });
    });

    document.querySelector('a[data-action="blog"]').addEventListener('click', (e) => {
        e.preventDefault();
        showBlogLayer();
    });
}

function showMapLayer() {
    document.getElementById('app-view').style.display = 'block';
    document.getElementById('blog-section').style.display = 'none';
    window.scrollTo({ top: document.getElementById('map-section').offsetTop - 100, behavior: 'smooth' });
}

async function showBlogLayer() {
    document.getElementById('app-view').style.display = 'none';
    document.getElementById('blog-section').style.display = 'block';

    // Load posts if not loaded
    const list = document.getElementById('posts-list');
    if (list.children.length === 0) {
        try {
            const res = await fetch(`data/posts.json?v=${Date.now()}`);
            if (res.ok) {
                const posts = await res.json();
                renderPosts(posts);
            }
        } catch (e) {
            console.error(e);
            list.innerHTML = '<div style="padding:20px">Nie udało się załadować postów.</div>';
        }
    }
}

function renderPosts(posts) {
    const list = document.getElementById('posts-list');
    list.innerHTML = '';
    list.className = 'feed-container';

    posts.forEach(post => {
        const wrapper = document.createElement('div');
        wrapper.className = 'social-post-embed';

        if (post.type === 'embed') {
            wrapper.innerHTML = post.content;
        } else {
            // Fallback for old custom posts just in case mixed
            wrapper.innerHTML = `<div style="padding:20px; color:white">Nieznany format posta</div>`;
        }
        list.appendChild(wrapper);
    });

    // Parse any XFBML tags (like fb-post) injected
    if (window.FB) {
        window.FB.XFBML.parse(list);
    }
}

// Detail View Logic
function showCastleDetail(castleId) {
    const castle = allCastles.find(c => c.id === castleId);
    if (!castle) return;

    // Switch views
    document.getElementById('map-section').style.display = 'none';
    document.getElementById('castle-detail-section').style.display = 'block';
    // Hide controls bar temporarily in detail view
    document.querySelector('.controls-bar').style.display = 'none';
    document.getElementById('breadcrumbs').style.display = 'none'; // Optional: hide breadcrumbs or update them

    // Populate data
    document.getElementById('detail-title').textContent = castle.name;
    document.getElementById('detail-location').innerHTML = `<i class="fa-solid fa-map-marker-alt"></i> ${castle.city}, ${capitalize(castle.region)}`;
    document.getElementById('detail-status').textContent = castle.status || 'Status nieznany';
    document.getElementById('detail-description').textContent = castle.description || 'Brak opisu.';

    // Link
    const linkBtn = document.getElementById('detail-wiki-link');
    if (castle.link) {
        linkBtn.href = castle.link;
        linkBtn.style.display = 'inline-block';
    } else {
        linkBtn.style.display = 'none';
    }

    // Gallery
    const galleryGrid = document.getElementById('detail-gallery-grid');
    galleryGrid.innerHTML = '';

    // Use images from data, or placeholders if empty
    let images = castle.images || [];

    // If no images, show 8 placeholders as requested by user "8 zdjęć" capacity
    // If we have some images, fill the rest with placeholders? Or just show what we have?
    // User asked "żeby każdy zamek mógł mieć 8 zdjęć", implying slots. Let's start with populated images + placeholders if empty.

    // For demo now: if empty, generate 4 placeholders
    if (images.length === 0) {
        for (let i = 0; i < 8; i++) {
            images.push(`https://images.unsplash.com/photo-1599577786435-08e08d1326c9?w=400&auto=format&fit=crop&q=60&text=Foto ${i + 1}`);
        }
    }

    images.slice(0, 8).forEach(imgSrc => {
        const item = document.createElement('div');
        item.className = 'gallery-item';
        item.innerHTML = `<img src="${imgSrc}" class="gallery-img" alt="${castle.name}">`;

        // Simple lightbox (open in new tab for now, or modal later)
        item.onclick = () => window.open(imgSrc, '_blank');

        galleryGrid.appendChild(item);
    });

    window.scrollTo({ top: document.getElementById('app-view').offsetTop - 100, behavior: 'smooth' });
}

// Update renderRoot to reset views correctly
const originalRenderRoot = renderRoot;
renderRoot = function () {
    document.getElementById('map-section').style.display = 'grid'; // Restore grid
    document.getElementById('castle-detail-section').style.display = 'none';
    document.querySelector('.controls-bar').style.display = 'flex';
    document.getElementById('breadcrumbs').style.display = 'block';
    originalRenderRoot();
}

// Override renderCastleCards to make whole card clickable
const originalRenderCastleCards = renderCastleCards;
renderCastleCards = function (castles) {
    listContainer.innerHTML = '';

    castles.forEach(castle => {
        const div = document.createElement('div');
        div.className = 'castle-card';
        // Placeholder image if necessary, dynamic later
        const imgUrl = 'https://images.unsplash.com/photo-1599577786435-08e08d1326c9?w=600&auto=format&fit=crop&q=60';

        div.innerHTML = `
            <div class="card-img" style="background-image: url('${imgUrl}')"></div>
            <div class="card-body">
                <span class="card-category">${castle.city}</span>
                <h3 class="card-title">${castle.name}</h3>
                <div class="card-info">
                   ${castle.description ? castle.description.substring(0, 100) + '...' : 'Brak opisu.'}
                </div>
                <div class="card-actions">
                     <!-- Action buttons (map) remain, but card click opens detail -->
                    <button class="btn-icon" onclick="event.stopPropagation(); focusOnMap(${castle.location.lat}, ${castle.location.lng})" title="Pokaż na mapie">
                        <i class="fa-solid fa-location-crosshairs"></i>
                    </button>
                    ${castle.link ? `<a href="${castle.link}" target="_blank" class="btn-icon" onclick="event.stopPropagation()" title="Więcej info"><i class="fa-solid fa-arrow-up-right-from-square"></i></a>` : ''}
                </div>
            </div>
        `;

        // Make whole card clickable
        div.onclick = () => showCastleDetail(castle.id);

        listContainer.appendChild(div);
    });
}
