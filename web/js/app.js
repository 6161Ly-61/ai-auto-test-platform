/* 平台前端主逻辑 */
(function () {
    'use strict';

    const $ = (id) => document.getElementById(id);
    const state = {
        currentView: 'workbench',
        currentApi: null,
        projects: [],
        selectedProject: localStorage.getItem('atp_project') || '',
        attachedFiles: []
    };

    function esc(s) {
        return String(s == null ? '' : s).replace(/[&<>"']/g, c =>
            ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    }

    function toast(msg, type) {
        const t = $('toast');
        t.textContent = msg;
        t.className = 'toast show' + (type ? ' ' + type : '');
        clearTimeout(t._timer);
        t._timer = setTimeout(() => { t.className = 'toast'; }, 3000);
    }

    function showLogin() {
        $('loginMask').classList.remove('hidden');
    }
    function hideLogin() {
        $('loginMask').classList.add('hidden');
    }

    function showModal(title, html) {
        $('genericTitle').textContent = title;
        $('genericBody').innerHTML = html;
        $('genericMask').classList.remove('hidden');
    }
    function hideModal() {
        $('genericMask').classList.add('hidden');
    }

    // ---------- 登录 ----------
    async function doLogin(e) {
        e.preventDefault();
        const err = $('loginError');
        err.textContent = '';
        const r = await API.login($('loginUser').value.trim(), $('loginPass').value.trim());
        if (r.ok && r.body && r.body.code === 0) {
            hideLogin();
            toast('登录成功', 'success');
            await loadProjects();
            renderWorkbench();
        } else {
            err.textContent = (r.body && r.body.message) || '登录失败，请检查账号密码';
        }
    }

    // ---------- 项目列表 ----------
    async function loadProjects() {
        const r = await API.get('/api/projects?page=1&page_size=100');
        if (r.ok && r.body && r.body.code === 0 && r.body.data) {
            state.projects = r.body.data.items || [];
            const sel = $('projectSelect');
            sel.innerHTML = '<option value="">请选择项目</option>' +
                state.projects.map(p => `<option value="${p.id}">${esc(p.name)}</option>`).join('');
            if (state.selectedProject && state.projects.some(p => String(p.id) === String(state.selectedProject))) {
                sel.value = state.selectedProject;
            } else if (state.projects.length) {
                sel.value = String(state.projects[0].id);
                state.selectedProject = String(state.projects[0].id);
                localStorage.setItem('atp_project', state.selectedProject);
            }
        }
    }

    function requireProject() {
        if (!state.selectedProject) {
            toast('请先在顶部选择或新建项目', 'error');
            return false;
        }
        return true;
    }

    // ---------- 左侧导航 ----------
    function renderNav() {
        const nav = $('navList');
        const wb = REGISTRY.workbench;
        let html = `<div class="nav-group">
            <button class="nav-item ${state.currentView === 'workbench' ? 'active' : ''}" data-view="workbench">
                <span class="nav-icon">${wb.icon}</span><span class="nav-label">${wb.name}</span>
            </button></div>`;

        REGISTRY.groups.forEach(g => {
            const isOpen = state.currentView === g.key;
            html += `<div class="nav-group">
                <button class="nav-item ${isOpen ? 'open' : ''}" data-group="${g.key}">
                    <span class="nav-icon">${g.icon}</span>
                    <span class="nav-label">${g.name}</span>
                    <span class="nav-arrow">▶</span>
                </button>
                <div class="nav-children ${isOpen ? 'show' : ''}" id="children-${g.key}">
                    ${g.apis.map(a => `<button class="nav-child ${state.currentApi === a.key ? 'active' : ''}"
                        data-api="${a.key}" data-group="${g.key}">
                        <span class="method-tag m-${a.method.toLowerCase()}">${a.method}</span>${a.name}
                    </button>`).join('')}
                </div>
            </div>`;
        });
        nav.innerHTML = html;

        nav.querySelectorAll('[data-view="workbench"]').forEach(b => b.onclick = () => {
            state.currentView = 'workbench'; state.currentApi = null;
            renderNav(); renderWorkbench(); setHeader('AI 指令工作台', wb.desc);
        });
        nav.querySelectorAll('[data-group]').forEach(b => b.onclick = () => {
            const key = b.getAttribute('data-group');
            const group = REGISTRY.groups.find(g => g.key === key);
            const wasOpen = b.classList.contains('open');
            state.currentView = key;
            state.currentApi = null;
            renderNav();
            if (!wasOpen) {
                $('children-' + key).classList.add('show');
                b.classList.add('open');
            }
            setHeader(group.name, `共 ${group.apis.length} 个功能，点击子项使用`);
        });
        nav.querySelectorAll('[data-api]').forEach(b => b.onclick = () => {
            const key = b.getAttribute('data-api');
            const gkey = b.getAttribute('data-group');
            const group = REGISTRY.groups.find(g => g.key === gkey);
            const api = group.apis.find(a => a.key === key);
            state.currentView = gkey; state.currentApi = key;
            renderNav(); renderApiPanel(api);
            setHeader(api.name, `${api.method} ${api.path} — ${api.desc}`);
        });
    }

    function setHeader(title, desc) {
        $('pageTitle').textContent = title;
        $('pageDesc').textContent = desc;
    }

    // ---------- AI 指令工作台 ----------
    function renderWorkbench() {
        const body = $('contentBody');
        body.innerHTML = `
        <div class="ai-workbench">
            <div class="ai-intro">
                <div class="spark">✦</div>
                <div>
                    <h3>让 AI 帮你处理测试任务</h3>
                    <p>在下方输入指令，例如“分析这份需求并生成测试用例”；也可以上传 Excel、Word、PDF 等需求文档。平台会把内容交给 AI 处理，并异步生成结果。</p>
                    <div class="quick-prompts">
                        <span class="quick-prompt">分析这段需求并生成测试用例</span>
                        <span class="quick-prompt">提取接口清单并设计接口用例</span>
                        <span class="quick-prompt">帮我梳理当前项目的测试场景</span>
                    </div>
                </div>
            </div>
            <div class="chat-area">
                <div class="chat-messages" id="chatMessages">
                    <div class="chat-empty">
                        <div class="big-icon">✦</div>
                        <div>输入指令或上传文档开始吧</div>
                    </div>
                </div>
                <div class="chat-composer">
                    <div class="composer-box">
                        <textarea class="composer-input" id="chatInput" placeholder="输入你的指令，例如：根据以下需求生成测试用例…（Ctrl+Enter 发送）"></textarea>
                        <div class="attached-list" id="attachedList"></div>
                        <div class="composer-bar">
                            <div class="composer-tools">
                                <button class="btn-attach" id="btnAttach">＋ 添加附件</button>
                                <span class="attach-hint">支持 Excel / Word / PDF / TXT / MD，单个不超过 20MB</span>
                                <input type="file" id="fileInput" multiple hidden
                                    accept=".xlsx,.xls,.docx,.doc,.pdf,.txt,.md,.csv">
                            </div>
                            <button class="btn-send" id="btnSend">发送 ➤</button>
                        </div>
                    </div>
                </div>
            </div>
        </div>`;

        $('btnAttach').onclick = () => $('fileInput').click();
        $('fileInput').onchange = (e) => {
            Array.from(e.target.files).forEach(f => state.attachedFiles.push(f));
            e.target.value = '';
            renderAttached();
        };
        $('btnSend').onclick = sendInstruction;
        $('chatInput').onkeydown = (e) => {
            if (e.ctrlKey && e.key === 'Enter') { e.preventDefault(); sendInstruction(); }
        };
        document.querySelectorAll('.quick-prompt').forEach(p => p.onclick = () => {
            $('chatInput').value = p.textContent;
            $('chatInput').focus();
        });
        renderAttached();
        restoreChat();
    }

    function renderAttached() {
        const el = $('attachedList');
        if (!el) return;
        el.innerHTML = state.attachedFiles.map((f, i) =>
            `<span class="file-chip">📎 ${esc(f.name)} <span class="x" data-idx="${i}">×</span></span>`
        ).join('');
        el.querySelectorAll('.x').forEach(x => x.onclick = () => {
            state.attachedFiles.splice(parseInt(x.getAttribute('data-idx')), 1);
            renderAttached();
        });
    }

    let chatHistory = [];
    function saveChat() { sessionStorage.setItem('atp_chat', JSON.stringify(chatHistory)); }
    function restoreChat() {
        try { chatHistory = JSON.parse(sessionStorage.getItem('atp_chat') || '[]'); } catch (e) { chatHistory = []; }
        chatHistory.forEach(m => appendMessage(m.role, m.text, m.files, false));
    }
    function appendMessage(role, text, files, persist = true) {
        const box = $('chatMessages');
        if (!box) return;
        if (box.querySelector('.chat-empty')) box.innerHTML = '';
        const div = document.createElement('div');
        div.className = 'msg ' + role;
        div.innerHTML = `
            <div class="msg-avatar">${role === 'user' ? '我' : 'AI'}</div>
            <div class="msg-content">
                <div class="msg-name">${role === 'user' ? '你' : 'AI 助手'}</div>
                <div class="msg-bubble">${esc(text)}</div>
                ${files && files.length ? `<div class="file-chips">${files.map(f => `<span class="file-chip">📎 ${esc(f)}</span>`).join('')}</div>` : ''}
            </div>`;
        box.appendChild(div);
        box.scrollTop = box.scrollHeight;
        if (persist) { chatHistory.push({role, text, files}); saveChat(); }
    }

    async function sendInstruction() {
        const input = $('chatInput');
        const text = input.value.trim();
        const files = state.attachedFiles.slice();
        if (!text && !files.length) { toast('请输入指令或添加附件', 'error'); return; }
        if (!requireProject()) return;

        appendMessage('user', text || '请分析我上传的文档', files.map(f => f.name));
        input.value = '';
        state.attachedFiles = [];
        renderAttached();

        const btn = $('btnSend');
        btn.disabled = true; btn.textContent = '处理中…';

        try {
            const r = await API.uploadRequirement(state.selectedProject, text, files);
            if (r.ok && r.body && r.body.code === 0) {
                const data = r.body.data || {};
                let info = `✅ 已提交，需求编号 ${data.requirement_id || '—'}。`;
                if (data.task_id) {
                    info += `\n正在生成测试用例（任务 ${data.task_id}），请稍候…`;
                    appendMessage('ai', info);
                    await pollTask(data.task_id);
                } else {
                    info += '\nAI 分析任务已排队。';
                    appendMessage('ai', info);
                }
            } else {
                appendMessage('ai', '⚠️ 提交失败：' + ((r.body && r.body.message) || '未知错误'));
            }
        } catch (e) {
            appendMessage('ai', '⚠️ 出错：' + e.message);
        } finally {
            btn.disabled = false; btn.textContent = '发送 ➤';
        }
    }

    async function pollTask(taskId) {
        const max = 30;
        for (let i = 0; i < max; i++) {
            await new Promise(r => setTimeout(r, 2000));
            const r = await API.getTask(state.selectedProject, taskId);
            if (!r.ok || !r.body || r.body.code !== 0) continue;
            const t = r.body.data || {};
            const status = t.status;
            if (status === 'success' || status === 'succeeded' || status === 'completed') {
                let result = t.result;
                if (typeof result === 'string') {
                    try { result = JSON.parse(result); } catch (e) {}
                }
                const ambiguities = result && Array.isArray(result.ambiguities) ? result.ambiguities.join('；') : '';
                const noKey = ambiguities.includes('请配置 LLM_API_KEY') || ambiguities.includes('未配置模型密钥');
                const cnt = result && typeof result === 'object'
                    ? (result.case_count ?? result.count ?? (Array.isArray(result.cases) ? result.cases.length : null))
                    : null;
                let summary;
                if (noKey) {
                    summary = '⚠️ 任务已执行完成，但未配置 AI 模型密钥，本次没有生成用例。\n请在项目根目录的 .env 文件中填写 LLM_API_KEY 后重新发送指令。';
                } else if (cnt === 0) {
                    summary = '任务已执行完成，但本次没有生成用例。请检查需求内容是否足够具体，或配置 AI 模型密钥后重试。';
                } else if (cnt != null) {
                    summary = `✅ 生成完成，共生成 ${cnt} 条测试用例。`;
                } else {
                    summary = '✅ 生成完成。\n' + JSON.stringify(result, null, 2).slice(0, 800);
                }
                appendMessage('ai', summary);
                return;
            }
            if (status === 'failed' || status === 'error') {
                appendMessage('ai', '⚠️ 生成失败：' + (t.error_msg || '未知原因'));
                return;
            }
        }
        appendMessage('ai', '任务仍在处理中，可在「需求与场景 → 查询生成任务」中查看进度。');
    }

    // ---------- 通用接口调用面板 ----------
    function renderApiPanel(api) {
        const body = $('contentBody');
        const params = api.params || [];
        const fields = params.map(p => {
            const full = (p.type === 'textarea' || p.label.includes('JSON'));
            const req = p.req ? '<span class="req">*</span>' : '';
            let input;
            if (p.type === 'select') {
                input = `<select data-param="${p.n}" data-in="${p.in}">
                    ${(p.options || []).map(o => `<option value="${esc(o)}" ${o === p.default ? 'selected' : ''}>${esc(o || '（全部）')}</option>`).join('')}
                </select>`;
            } else if (p.type === 'textarea') {
                input = `<textarea data-param="${p.n}" data-in="${p.in}" placeholder="请输入 JSON">${esc(p.default || '')}</textarea>`;
            } else {
                input = `<input type="${p.type === 'password' ? 'password' : (p.type === 'number' ? 'number' : 'text')}"
                    data-param="${p.n}" data-in="${p.in}" value="${esc(p.default || '')}">`;
            }
            return `<div class="form-group ${full ? 'full' : ''}">
                <label>${esc(p.label)}${req}</label>${input}
                ${p.in === 'path' ? '<span class="hint">路径参数，会替换地址中的占位符</span>' : ''}
                ${p.bodyRaw ? '<span class="hint">此内容将作为完整请求体发送</span>' : ''}
            </div>`;
        }).join('');

        const prefillProject = (api.path.includes('{project_id}') || params.some(p => p.n === 'project_id'))
            && state.selectedProject;

        body.innerHTML = `
        <div class="card api-panel">
            <div class="endpoint-bar">
                <span class="method-tag m-${api.method.toLowerCase()}">${api.method}</span>
                <span class="endpoint-path">${esc(api.path)}</span>
                <span class="endpoint-desc">${esc(api.desc)}</span>
            </div>
            <div class="form-grid">
                ${fields || '<div class="empty-hint">此功能无需参数，直接点击"发送请求"</div>'}
            </div>
            <div class="panel-actions">
                <button class="btn btn-primary" id="btnCall">发送请求</button>
                <button class="btn" id="btnClear">清空结果</button>
            </div>
            <div class="response-box hidden" id="responseBox">
                <div class="response-head">
                    <span>响应结果</span>
                    <span class="status-badge" id="statusBadge"></span>
                </div>
                <div class="response-body" id="responseBody"></div>
            </div>
        </div>`;

        $('btnCall').onclick = () => callApi(api);
        $('btnClear').onclick = () => $('responseBox').classList.add('hidden');

        if (prefillProject) {
            body.querySelectorAll('[data-param="project_id"]').forEach(el => { el.value = state.selectedProject; });
        }
    }

    async function callApi(api) {
        const inputs = document.querySelectorAll('.api-panel [data-param]');
        let path = api.path;
        const query = {};
        const bodyObj = {};
        let rawBody = null;

        for (const el of inputs) {
            const name = el.getAttribute('data-param');
            const where = el.getAttribute('data-in');
            let val = el.value.trim();
            if (!val) continue;
            const paramDef = (api.params || []).find(p => p.n === name);
            if (paramDef && paramDef.bodyRaw) {
                try { rawBody = JSON.parse(val); }
                catch (e) { toast('JSON 格式错误：' + e.message, 'error'); return; }
                continue;
            }
            if (where === 'path') path = path.replace('{' + name + '}', encodeURIComponent(val));
            else if (where === 'query') query[name] = val;
            else bodyObj[name] = val;
        }

        const qs = Object.keys(query).map(k => encodeURIComponent(k) + '=' + encodeURIComponent(query[k])).join('&');
        const finalPath = path + (qs ? '?' + qs : '');
        const payload = rawBody !== null ? rawBody : bodyObj;

        let r;
        switch (api.method) {
            case 'GET': r = await API.get(finalPath); break;
            case 'POST': r = await API.post(finalPath, payload); break;
            case 'PUT': r = await API.put(finalPath, payload); break;
            case 'DELETE': r = await API.del(finalPath); break;
            default: r = await API.get(finalPath);
        }

        const box = $('responseBox');
        const badge = $('statusBadge');
        const out = $('responseBody');
        box.classList.remove('hidden');
        badge.textContent = 'HTTP ' + r.status;
        badge.className = 'status-badge ' + (r.ok ? 'status-ok' : 'status-err');
        out.textContent = JSON.stringify(r.body, null, 2);
    }

    // ---------- 初始化 ----------
    async function init() {
        $('loginForm').addEventListener('submit', doLogin);
        $('btnLogout').onclick = () => {
            API.setToken('');
            showLogin();
            toast('已退出登录');
        };
        $('genericClose').onclick = hideModal;
        $('genericMask').onclick = (e) => { if (e.target === $('genericMask')) hideModal(); };
        $('projectSelect').onchange = (e) => {
            state.selectedProject = e.target.value;
            localStorage.setItem('atp_project', state.selectedProject);
        };
        $('mobileMenu').onclick = () => $('sidebar').classList.toggle('show');

        renderNav();
        if (API.token) {
            hideLogin();
            await loadProjects();
        } else {
            showLogin();
        }
        renderWorkbench();
        setHeader('AI 指令工作台', REGISTRY.workbench.desc);
    }

    window.ATP = { showLogin, toast };
    document.addEventListener('DOMContentLoaded', init);
})();
