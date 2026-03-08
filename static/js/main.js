// Global State
let currentUserUID = '';
let latestPrices = {};
let userFavorites = [];
let currentCategory = 'gold'; // Track active category for settings

// 1. Define Category Varieties (ByteDance Standard Data Structure)
const CATEGORY_VARIETIES = {
    gold: [
        { id: 'core_gold_price', name: '天眼金价' },
        { id: 'gold_sale', name: '黄金卖出价' },
        { id: 'gold_buy', name: '黄金买入价' },
        { id: 'xau_usd', name: '伦敦金($)' },
        { id: 'au_td', name: '黄金T+D' },
        { id: 'au_9999', name: '黄金9999' },
        { id: 'au_9995', name: '黄金9995' },
        { id: 'au_2506', name: '沪金主力' },
        { id: 'g_comex', name: 'COMEX黄金' },
        { id: 'etf_gold', name: '黄金ETF' }
    ],
    silver: [
        { id: 'core_silver_price', name: '天眼银价' },
        { id: 'xag_usd', name: '伦敦银($)' },
        { id: 'ag_td', name: '白银T+D' },
        { id: 'ag_2506', name: '沪银主力' },
        { id: 's_comex', name: 'COMEX白银' },
        { id: 'ag_9999', name: '白银9999' },
        { id: 'etf_silver', name: '白银ETF' }
    ],
    platinum: [
        { id: 'core_platinum_price', name: '天眼铂金' },
        { id: 'xpt_usd', name: '伦敦铂($)' },
        { id: 'pt_td', name: '铂金T+D' },
        { id: 'pt_9995', name: '铂金9995' },
        { id: 'p_comex', name: 'COMEX铂金' },
        { id: 'etf_platinum', name: '铂金ETF' }
    ],
    store: [
        { id: 'ctf', name: '周大福' },
        { id: 'css', name: '周生生' },
        { id: 'lf', name: '老凤祥' }
    ]
};

// Home Tab Mapping
const TAB_MAPPING = {
    '黄金': 'gold',
    '白银': 'silver',
    '铂金': 'platinum',
    '金店': 'store'
};

// Helper to handle both click and touchstart
function addMultiEvent(element, fn) {
    if (!element) return;
    let isTouch = false;
    let startX, startY;
    element.addEventListener('touchstart', function(e) {
        isTouch = true;
        startX = e.touches[0].clientX;
        startY = e.touches[0].clientY;
    }, {passive: true});
    element.addEventListener('touchend', function(e) {
        if (!isTouch) return;
        const endX = e.changedTouches[0].clientX;
        const endY = e.changedTouches[0].clientY;
        if (Math.abs(endX - startX) < 10 && Math.abs(endY - startY) < 10) {
            e.preventDefault();
            fn.call(this, e);
        }
        isTouch = false;
    }, {passive: false});
    element.addEventListener('click', function(e) {
        fn.call(this, e);
    });
}

// 1. User Identity Management
function getUID() {
    let uid = localStorage.getItem('gold_monitor_uid');
    if (!uid) {
        uid = 'user_' + Math.random().toString(36).substr(2, 9);
        localStorage.setItem('gold_monitor_uid', uid);
    }
    return uid;
}

// 2. API Calls
async function fetchUserFavorites() {
    try {
        const res = await fetch(`/api/favorites?uid=${currentUserUID}`);
        const data = await res.json();
        if (data.success) {
            userFavorites = data.data;
            renderSelfTab();
            // Update the currently visible variety list checkboxes
            renderVarietyList(currentCategory);
        }
    } catch (e) {
        console.error('Failed to fetch favorites', e);
    }
}

async function apiAddFavorite(goodsId, goodsName) {
    try {
        await fetch('/api/favorites/add', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ uid: currentUserUID, goods_id: goodsId, goods_name: goodsName })
        });
    } catch (e) {
        console.error('Add favorite failed', e);
    }
}

async function apiDeleteFavorite(goodsId) {
    try {
        await fetch('/api/favorites/delete', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ uid: currentUserUID, goods_id: goodsId })
        });
    } catch (e) {
        console.error('Delete favorite failed', e);
    }
}

async function fetchPrices() {
    try {
        const res = await fetch('/get-price');
        const data = await res.json();
        if (data.code === 200 && data.data) {
            latestPrices = data.data;
            renderAllTabs();
        }
    } catch (e) {
        console.error('Price fetch failed', e);
    }
}

// 3. Rendering Logic
function renderAllTabs() {
    renderSelfTab();
    renderCategoryTab('gold');
    renderCategoryTab('silver');
    renderCategoryTab('platinum');
    renderCategoryTab('store');
}

function renderSelfTab() {
    const tbody = document.getElementById('self-price-body');
    if (!tbody) return;
    
    tbody.innerHTML = '';
    if (userFavorites.length === 0) {
        tbody.innerHTML = '<tr><td colspan="3" style="text-align:center;color:#999;padding:20px;">暂无自选品种，请去设置添加</td></tr>';
        return;
    }

    userFavorites.forEach(fav => {
        const price = latestPrices[fav.goods_id] || '--';
        const change = '--'; 
        const changeClass = '';
        
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${fav.goods_name}<br><span class="code">${fav.goods_id}</span></td>
            <td class="price">${price}</td>
            <td class="change ${changeClass}">${change}</td>
        `;
        tbody.appendChild(tr);
    });
}

function renderCategoryTab(type) {
    const tabId = `tab-${type}`;
    const container = document.getElementById(tabId);
    if (!container) return;
    
    let table = container.querySelector('.price-table');
    if (!table) {
        table = document.createElement('table');
        table.className = 'price-table';
        // Special header for store
        if (type === 'store') {
            table.innerHTML = `<thead><tr><th>金店名称</th><th>黄金价格</th><th>更新时间</th></tr></thead><tbody></tbody>`;
        } else {
            table.innerHTML = `<thead><tr><th>名称</th><th>最新价</th><th>涨跌幅</th></tr></thead><tbody></tbody>`;
        }
        container.innerHTML = '';
        container.appendChild(table);
    }
    
    const tbody = table.querySelector('tbody');
    tbody.innerHTML = '';
    
    const items = CATEGORY_VARIETIES[type] || [];
    items.forEach(item => {
        const price = latestPrices[item.id] || '--';
        
        const tr = document.createElement('tr');
        if (type === 'store') {
             // Store specific row
             const time = new Date().toLocaleTimeString(); // Mock update time
             tr.innerHTML = `
                <td>${item.name}</td>
                <td class="price">${price}</td>
                <td class="change" style="background:none;color:#666;">${time}</td>
            `;
        } else {
            // Generic row
            const change = '--';
            tr.innerHTML = `
                <td>${item.name}<br><span class="code">${item.id}</span></td>
                <td class="price">${price}</td>
                <td class="change">${change}</td>
            `;
        }
        tbody.appendChild(tr);
    });
}

// New: Render Category Tabs in Settings Panel
function renderCategoryTabs() {
    const varietiesPanel = document.getElementById('tab-varieties');
    if (!varietiesPanel) return;

    // Avoid duplicate rendering
    if (varietiesPanel.querySelector('.category-tabs')) return;

    const categoryTabContainer = document.createElement('div');
    categoryTabContainer.className = 'category-tabs';
    categoryTabContainer.style = `
        display: flex;
        margin-bottom: 16px;
        border-bottom: 1px solid #eee;
        padding-bottom: 8px;
        overflow-x: auto;
        white-space: nowrap;
        -webkit-overflow-scrolling: touch;
    `;

    Object.keys(TAB_MAPPING).forEach((tabName, index) => {
        const categoryKey = TAB_MAPPING[tabName];
        const tab = document.createElement('div');
        tab.className = `category-tab ${index === 0 ? 'active' : ''}`;
        tab.dataset.category = categoryKey;
        
        // Initial Styles
        const isActive = index === 0;
        tab.style = `
            padding: 8px 16px;
            cursor: pointer;
            color: ${isActive ? '#165dff' : '#666'};
            font-weight: ${isActive ? 500 : 400};
            border-bottom: ${isActive ? '2px solid #165dff' : '2px solid transparent'};
            flex-shrink: 0;
        `;
        tab.textContent = tabName;

        addMultiEvent(tab, () => {
            // Update active state
            document.querySelectorAll('.category-tab').forEach(t => {
                t.classList.remove('active');
                t.style.color = '#666';
                t.style.fontWeight = 400;
                t.style.borderBottom = '2px solid transparent';
            });
            tab.classList.add('active');
            tab.style.color = '#165dff';
            tab.style.fontWeight = 500;
            tab.style.borderBottom = '2px solid #165dff';

            currentCategory = categoryKey;
            renderVarietyList(categoryKey);
        });

        categoryTabContainer.appendChild(tab);
    });

    // Insert after the header
    const header = varietiesPanel.querySelector('.content-header');
    if (header) {
        varietiesPanel.insertBefore(categoryTabContainer, header.nextSibling);
    } else {
        varietiesPanel.insertBefore(categoryTabContainer, varietiesPanel.firstChild);
    }

    // Initialize first category
    renderVarietyList('gold');
}

function renderVarietyList(category) {
    const varietyList = document.querySelector('.varieties-list');
    if (!varietyList) return;

    varietyList.innerHTML = '';
    
    // Update grid style for list
    varietyList.style.display = 'grid';
    // varietyList.style.gridTemplateColumns = 'repeat(2, 1fr)'; // Already in CSS
    // varietyList.style.gap = '12px'; // Already in CSS

    const varieties = CATEGORY_VARIETIES[category] || [];

    varieties.forEach(variety => {
        const isChecked = userFavorites.some(f => f.goods_id === variety.id);
        
        const item = document.createElement('div');
        item.className = 'variety-item';
        // item.style is handled by CSS class usually, but adding flex here to ensure alignment
        item.style.display = 'flex';
        item.style.alignItems = 'center';
        
        const checkbox = document.createElement('input');
        checkbox.type = 'checkbox';
        checkbox.id = `variety-${variety.id}`;
        checkbox.value = variety.id;
        checkbox.checked = isChecked;
        checkbox.style.marginRight = '8px';
        
        const label = document.createElement('label');
        label.htmlFor = `variety-${variety.id}`;
        label.textContent = variety.name;
        label.style.flex = '1';
        label.style.cursor = 'pointer';

        item.appendChild(checkbox);
        item.appendChild(label);
        varietyList.appendChild(item);

        // Event Listener
        checkbox.addEventListener('change', async () => {
            if (checkbox.checked) {
                await apiAddFavorite(variety.id, variety.name);
            } else {
                await apiDeleteFavorite(variety.id);
            }
            // Update local state immediately for UI responsiveness
            await fetchUserFavorites(); 
            // Refresh home tab content for this category to reflect changes (if any logic depends on it)
            renderCategoryTab(category);
        });
    });
}

// 4. Initialization
window.onload = function() {
    currentUserUID = getUID();
    console.log("Current User UID:", currentUserUID);

    initPriceTabSwitch();
    initSettingPanel();
    
    // Initial fetch
    fetchUserFavorites().then(() => {
        fetchPrices();
    });
    
    setInterval(fetchPrices, 10000); 
};

function initPriceTabSwitch() { 
    const tabItems = document.querySelectorAll('.tab-header .tab-item'); 
    const tabContents = document.querySelectorAll('.price-main .tab-content'); 
    tabItems.forEach(item => { 
        addMultiEvent(item, () => { 
            tabItems.forEach(tab => tab.classList.remove('active')); 
            tabContents.forEach(content => content.classList.remove('active')); 
            item.classList.add('active'); 
            document.getElementById(`tab-${item.dataset.tab}`).classList.add('active'); 
            
            if (item.dataset.tab === 'self') {
                fetchUserFavorites();
            }
        }); 
    }); 
} 

function initSettingPanel() { 
    const settingBtn = document.getElementById('settingBtn'); 
    const settingPanel = document.getElementById('settingPanel'); 
    const closeSettingBtn = document.getElementById('closeSettingBtn'); 

    addMultiEvent(settingBtn, () => { 
        settingPanel.classList.add('show'); 
        document.body.style.overflow = 'hidden'; 
        fetchUserFavorites(); 
        // Render category tabs if not already rendered
        renderCategoryTabs();
    }); 
    addMultiEvent(closeSettingBtn, () => { 
        settingPanel.classList.remove('show'); 
        document.body.style.overflow = 'auto'; 
    }); 
    
    // Navigation Tabs
    const navItems = document.querySelectorAll('.panel-nav .nav-item'); 
    const panelContents = document.querySelectorAll('.panel-content .tab-content'); 
    navItems.forEach(item => { 
        addMultiEvent(item, () => { 
            navItems.forEach(nav => nav.classList.remove('active')); 
            panelContents.forEach(tab => tab.classList.remove('active')); 
            const tabKey = item.dataset.tab; 
            item.classList.add('active'); 
            document.getElementById(`tab-${tabKey}`).classList.add('active'); 
        }); 
    }); 

    // Alias Logic
    const addAliasBtn = document.getElementById('addAlias'); 
    const aliasList = document.getElementById('aliasList'); 
    if (addAliasBtn && aliasList) { 
        addMultiEvent(addAliasBtn, () => { 
            const newAlias = document.createElement('div'); 
            newAlias.className = 'alias-item'; 
            newAlias.innerHTML = ` 
                <input type="text" class="alias-original" placeholder="原品种名称"> 
                <span class="alias-sep">→</span> 
                <input type="text" class="alias-display" placeholder="展示名称"> 
                <button class="btn-small btn-danger del-alias">删除</button> 
            `; 
            aliasList.appendChild(newAlias); 
            const delBtn = newAlias.querySelector('.del-alias');
            addMultiEvent(delBtn, (e) => { 
                e.stopPropagation();
                newAlias.remove(); 
            }); 
        }); 
    } 
    document.querySelectorAll('.del-alias').forEach(btn => { 
        addMultiEvent(btn, (e) => { 
            e.stopPropagation();
            btn.closest('.alias-item').remove(); 
        }); 
    });

    // Save Config
    const saveConfigBtn = document.getElementById('saveConfigBtn'); 
    addMultiEvent(saveConfigBtn, async () => { 
        const config = { 
            wechatWebhook: document.getElementById('webhookInput').value, 
            apiUrl: document.getElementById('apiUrlInput').value,
            cronSeconds: document.getElementById('cronInput').value, 
            cronExpression: `*/${document.getElementById('cronInput').value || 30} * * * * *`, 
            aliases: Array.from(document.querySelectorAll('.alias-item')).map(item => ({ 
                original: item.querySelector('.alias-original').value, 
                display: item.querySelector('.alias-display').value 
            })), 
            alertThreshold: { 
                gold_upper: document.getElementById('gold_upper').value, 
                gold_lower: document.getElementById('gold_lower').value 
            }, 
            pushTemplate: document.querySelector('.template-input').value 
        }; 

        try { 
            const res = await fetch('/save-config', { 
                method: 'POST', 
                headers: {'Content-Type': 'application/json'}, 
                body: JSON.stringify(config) 
            }); 
            const data = await res.json(); 
            if (data.success) { 
                alert('✅ 配置保存成功！'); 
                // Close settings panel on success
                document.getElementById('settingPanel').classList.remove('show');
                document.body.style.overflow = 'auto';
            } else { 
                alert(`❌ 保存失败：${data.msg}`); 
            } 
        } catch (e) { 
            alert('❌ 保存失败，请检查服务是否正常'); 
            console.error(e); 
        } 
    }); 

    // Test Push
    const testPushBtn = document.getElementById('testPushBtn'); 
    addMultiEvent(testPushBtn, async () => { 
        const webhook = document.getElementById('webhookInput').value; 
        if (!webhook) { 
            alert('请先填写企微Webhook地址'); 
            return; 
        } 
        try { 
            const res = await fetch('/test-push', { 
                method: 'POST', 
                headers: {'Content-Type': 'application/json'}, 
                body: JSON.stringify({webhook}) 
            }); 
            const data = await res.json(); 
            if (data.success) { 
                alert('✅ 测试推送成功！'); 
            } else { 
                alert(`❌ 推送失败：${data.msg}`); 
            } 
        } catch (e) { 
            alert('❌ 推送失败'); 
            console.error(e); 
        } 
    });

    // Test Webhook Connectivity
    const testWebhookBtn = document.getElementById('testWebhookBtn');
    if (testWebhookBtn) {
        addMultiEvent(testWebhookBtn, async () => {
             const webhook = document.getElementById('webhookInput').value;
             if (!webhook) {
                alert('请先填写企微Webhook地址');
                return;
             }
             try { 
                const res = await fetch('/test-push', { 
                    method: 'POST', 
                    headers: {'Content-Type': 'application/json'}, 
                    body: JSON.stringify({webhook}) 
                }); 
                const data = await res.json(); 
                if (data.success) { 
                    alert('✅ 连通性测试通过！'); 
                } else { 
                    alert(`❌ 测试失败：${data.msg}`); 
                } 
            } catch (e) { 
                alert('❌ 测试失败'); 
                console.error(e); 
            } 
        });
    }
}
