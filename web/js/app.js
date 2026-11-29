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
            renderNav();
            if (CUSTOM_VIEWS[key]) {
                CUSTOM_VIEWS[key]();
                setHeader(api.name, api.desc);
            } else {
                renderApiPanel(api);
                setHeader(api.name, `${api.method} ${api.path} — ${api.desc}`);
            }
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
                    <p>在下方输入需求内容或上传 Excel、Word、PDF 文档，平台会自动生成测试用例并同步到左侧「测试用例」列表，之后可直接勾选执行、自动出报告。</p>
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
                const mode = result && result.mode ? result.mode : '';
                let summary;
                if (cnt > 0) {
                    if (mode === '本地规则生成' || ambiguities.includes('本地规则生成')) {
                        summary = `⚠️ 已生成 ${cnt} 条用例（本地规则生成，未调用 AI 模型），建议人工复核。\n点击左侧「测试用例 → 查看用例列表」即可查看并直接发起执行。`;
                    } else {
                        summary = `✅ 生成完成，共 ${cnt} 条测试用例。已同步到「测试用例 → 查看用例列表」，可直接发起执行。`;
                    }
                } else if (noKey) {
                    summary = '⚠️ 任务已执行完成，但未配置 AI 模型密钥，本次没有生成用例。\n请在项目根目录的 .env 文件中填写 LLM_API_KEY 后重新发送指令。';
                } else if (cnt === 0) {
                    summary = '任务已执行完成，但本次没有生成用例。请检查需求内容是否足够具体，或配置 AI 模型密钥后重试。';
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

    // ---------- 定制业务页面：用例 / 执行 / 报告 ----------
    const CUSTOM_VIEWS = {
        'case.list': renderCaseList,
        'run.create': renderRunCreate,
        'run.list': renderRunList,
        'report.list': renderReportList
    };

    function friendlyType(t) {
        return t === 'ui' ? '界面用例' : (t === 'api' ? '接口用例' : (t || '—'));
    }
    function friendlyStatus(s) {
        const map = {
            queued: '排队中', running: '执行中', success: '已完成', passed: '通过',
            failed: '失败', blocked: '阻塞', error: '错误', partial: '部分通过',
            pending: '待处理', approved: '已通过评审', rejected: '已驳回',
            generating: '生成中', enabled: '正常'
        };
        return map[s] || s || '—';
    }
    function statusClass(s) {
        if (['success', 'passed', 'approved', 'enabled'].includes(s)) return 'ok';
        if (['failed', 'error', 'rejected'].includes(s)) return 'bad';
        if (['blocked', 'partial', 'pending', 'queued', 'generating'].includes(s)) return 'warn';
        return '';
    }
    function openApi(key) {
        const group = REGISTRY.groups.find(g => g.apis.some(a => a.key === key));
        const api = group.apis.find(a => a.key === key);
        state.currentView = group.key;
        state.currentApi = key;
        renderNav();
        if (CUSTOM_VIEWS[key]) { CUSTOM_VIEWS[key](); setHeader(api.name, api.desc); }
        else { renderApiPanel(api); setHeader(api.name, `${api.method} ${api.path} — ${api.desc}`); }
    }
    async function fetchList(path) {
        const r = await API.get(path);
        if (!r.ok || !r.body || r.body.code !== 0) {
            toast((r.body && r.body.message) || '加载失败', 'error');
            return null;
        }
        return r.body.data || {};
    }

    async function renderCaseList() {
        if (!requireProject()) return;
        const body = $('contentBody');
        body.innerHTML = `<div class="card">
            <div class="view-head">
                <div><h3>测试用例列表</h3><p>在 AI 指令工作台生成或上传需求后，用例会自动同步到这里。勾选后可直接发起执行。</p></div>
                <button class="btn btn-primary" id="goRun">发起执行 →</button>
            </div>
            <div id="caseTableWrap"><div class="empty-hint">正在加载用例…</div></div>
        </div>`;
        $('goRun').onclick = () => openApi('run.create');
        const data = await fetchList(`/api/projects/${state.selectedProject}/cases?page=1&page_size=100`);
        if (!data) return;
        const items = data.items || [];
        if (!items.length) {
            $('caseTableWrap').innerHTML = '<div class="empty-hint">当前项目还没有用例。请到「AI 指令工作台」上传需求并生成测试用例。</div>';
            return;
        }
        $('caseTableWrap').innerHTML = `<table class="data-table">
            <thead><tr><th>用例名称</th><th>类型</th><th>优先级</th><th>状态</th><th>预期结果</th><th>操作</th></tr></thead>
            <tbody>${items.map(c => `<tr>
                <td>${esc(c.case_name)}</td>
                <td>${friendlyType(c.case_type)}</td>
                <td>${esc(c.priority || '—')}</td>
                <td><span class="status-pill ${statusClass(c.review_status)}">${friendlyStatus(c.review_status)}</span></td>
                <td><div class="case-desc" title="${esc(c.expected || '')}">${esc(c.expected || '—')}</div></td>
                <td><button class="link-btn" data-run-case="${c.id}">执行</button></td>
            </tr>`).join('')}</tbody></table>`;
        $('caseTableWrap').querySelectorAll('[data-run-case]').forEach(btn => {
            btn.onclick = () => {
                state.preselectCases = [Number(btn.getAttribute('data-run-case'))];
                openApi('run.create');
            };
        });
    }

    async function renderRunCreate() {
        if (!requireProject()) return;
        const body = $('contentBody');
        body.innerHTML = `<div class="card">
            <div class="view-head">
                <div><h3>发起执行</h3><p>从下面的用例中勾选要执行的项目，点击"开始执行"即可。系统会自动生成测试报告。</p></div>
                <button class="btn" id="reloadCases">刷新用例</button>
            </div>
            <div id="runCaseWrap"><div class="empty-hint">正在加载用例…</div></div>
            <div class="panel-actions">
                <button class="btn btn-primary" id="startRun">▶ 开始执行</button>
                <button class="btn" id="selectAll">全选</button>
                <button class="btn" id="selectNone">全不选</button>
            </div>
            <div id="runProgress"></div>
        </div>`;
        $('reloadCases').onclick = renderRunCreate;
        await loadRunCases();
        $('selectAll').onclick = () => document.querySelectorAll('.run-case input').forEach(i => { i.checked = true; });
        $('selectNone').onclick = () => document.querySelectorAll('.run-case input').forEach(i => { i.checked = false; });
        $('startRun').onclick = startRun;
    }

    async function loadRunCases() {
        const wrap = $('runCaseWrap');
        if (!wrap) return;
        const data = await fetchList(`/api/projects/${state.selectedProject}/cases?page=1&page_size=100`);
        if (!data) return;
        const items = data.items || [];
        if (!items.length) {
            wrap.innerHTML = '<div class="empty-hint">暂无用例。请先到 AI 指令工作台生成测试用例。</div>';
            return;
        }
        const preselect = state.preselectCases || [];
        wrap.innerHTML = `<div class="run-case-list">${items.map(c => `<label class="run-case">
            <input type="checkbox" class="run-case-check" value="${c.id}" ${preselect.includes(c.id) ? 'checked' : ''}>
            <span><span class="case-name">${esc(c.case_name)}</span>
            <span class="case-meta"> · ${friendlyType(c.case_type)} · ${esc(c.priority || 'P2')} · ${friendlyStatus(c.review_status)}<br>
            ${esc(c.expected || '未填写预期结果')}</span></span>
        </label>`).join('')}</div>`;
        state.preselectCases = [];
    }

    async function startRun() {
        const ids = Array.from(document.querySelectorAll('.run-case-check:checked')).map(i => Number(i.value));
        if (!ids.length) { toast('请至少勾选一条测试用例', 'error'); return; }
        const btn = $('startRun');
        btn.disabled = true; btn.textContent = '执行中…';
        const progress = $('runProgress');
        progress.innerHTML = '<div class="run-stats">正在提交执行任务，请稍候…</div>';
        try {
            const r = await API.post(`/api/runs?project_id=${state.selectedProject}`, { case_ids: ids });
            if (!r.ok || !r.body || r.body.code !== 0) {
                progress.innerHTML = `<div class="run-stats">发起失败：${esc((r.body && r.body.message) || '未知错误')}</div>`;
                return;
            }
            const { run_id, task_id } = r.body.data;
            progress.innerHTML = `<div class="run-stats">已发起批次 #${run_id}，正在执行 ${ids.length} 条用例…</div>`;
            let final = null;
            for (let i = 0; i < 90; i++) {
                await new Promise(res => setTimeout(res, 1000));
                const t = await API.getTask(state.selectedProject, task_id);
                if (!t.ok || !t.body || t.body.code !== 0) continue;
                final = t.body.data || {};
                if (['success', 'failed', 'error'].includes(final.status)) break;
            }
            const run = await fetchList(`/api/runs/${run_id}?project_id=${state.selectedProject}`);
            let items = [];
            for (let i = 0; i < 15; i++) {
                const reports = await fetchList(`/api/reports?project_id=${state.selectedProject}`);
                items = Array.isArray(reports) ? reports : ((reports && reports.items) || []);
                if (items.length && !['pending', 'generating', 'queued'].includes(items[0].status)) break;
                await new Promise(res => setTimeout(res, 1000));
            }
            const latest = items[0];
            const reportHtml = latest
                ? `<div class="view-head" style="margin-top:14px"><div><h3>自动生成的报告</h3><p>${esc(latest.name)} · ${friendlyStatus(latest.status)}</p></div>
                   <div class="report-links">
                     <button class="link-btn" data-dl="docx" data-id="${latest.id}">下载 Word</button>
                     <button class="link-btn" data-dl="md" data-id="${latest.id}">下载 Markdown</button>
                     <button class="link-btn" data-dl="html" data-id="${latest.id}">下载网页版</button>
                   </div></div>`
                : '<div class="view-head" style="margin-top:14px"><p>报告正在生成中，可稍后在「测试报告」中查看。</p></div>';
            const hint = run && run.error > 0
                ? '<p style="font-size:12px;color:var(--text-3);margin-top:12px;line-height:1.7">提示：界面用例需要 agent-browser 浏览器服务配合执行，未启动时结果会如实记为"错误"，不会误判为通过。接口用例不受影响。详情可查看报告。</p>'
                : '';
            progress.innerHTML = `<div class="view-head" style="margin-top:16px"><h3>执行完成</h3>
                <span class="status-pill ${statusClass(run && run.status)}">${friendlyStatus(run && run.status)}</span></div>
                <div class="run-stats">
                    <div><b>${run ? run.total : '—'}</b>用例总数</div>
                    <div><b>${run ? run.passed : '—'}</b>通过</div>
                    <div><b>${run ? run.failed : '—'}</b>失败</div>
                    <div><b>${run ? run.blocked : '—'}</b>阻塞</div>
                    <div><b>${run ? run.error : '—'}</b>错误</div>
                </div>${hint}${reportHtml}`;
            progress.querySelectorAll('[data-dl]').forEach(b => {
                b.onclick = async () => {
                    try {
                        await API.download(`/api/reports/${b.getAttribute('data-id')}/download?project_id=${state.selectedProject}&format=${b.getAttribute('data-dl')}`,
                            `测试报告.${b.getAttribute('data-dl')}`);
                    } catch (e) { toast(e.message, 'error'); }
                };
            });
        } catch (e) {
            progress.innerHTML = `<div class="run-stats">出错：${esc(e.message)}</div>`;
        } finally {
            btn.disabled = false; btn.textContent = '▶ 开始执行';
        }
    }

    // ---------- 通用接口调用面板 ----------
    function renderApiPanel(api) {
        const body = $('contentBody');
        // 项目统一由顶部选择器决定，不再要求用户填写“项目ID”
        const params = (api.params || []).filter(p => p.n !== 'project_id');
        const fields = params.map(p => {
            const full = (p.type === 'textarea' || p.label.includes('JSON'));
            const req = p.req ? '<span class="req">*</span>' : '';
            let input;
            if (p.type === 'select') {
                input = `<select data-param="${p.n}" data-in="${p.in}">
                    ${(p.options || []).map(o => {
                        let label = o || '（全部）';
                        if (p.n === 'case_type') label = o === 'ui' ? '界面用例' : (o === 'api' ? '接口用例' : '（全部）');
                        if (p.n === 'role') label = ({admin:'管理员', test_lead:'测试负责人', test_engineer:'测试工程师'})[o] || o;
                        if (p.n === 'status' && ['new','fixed','retesting','closed'].includes(o)) label = ({new:'新建', fixed:'已修复', retesting:'复测中', closed:'已关闭'})[o];
                        return `<option value="${esc(o)}" ${o === p.default ? 'selected' : ''}>${esc(label)}</option>`;
                    }).join('')}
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

    }

    async function callApi(api) {
        const inputs = document.querySelectorAll('.api-panel [data-param]');
        const needsProject = api.path.includes('{project_id}') || (api.params || []).some(p => p.n === 'project_id');
        if (needsProject && !state.selectedProject) { toast('请先在顶部选择项目', 'error'); return; }
        let path = api.path.replace('{project_id}', encodeURIComponent(state.selectedProject || ''));
        const query = {};
        if (needsProject && !api.path.includes('{project_id}')) query.project_id = state.selectedProject;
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

    async function renderRunList() {
        if (!requireProject()) return;
        const body = $('contentBody');
        body.innerHTML = `<div class="card">
            <div class="view-head"><div><h3>执行记录</h3><p>这里查看每次执行的统计结果，点击"查看结果"可看每条用例的状态。</p></div>
            <button class="btn btn-primary" id="goRun2">发起执行 →</button></div>
            <div id="runTableWrap"><div class="empty-hint">正在加载执行记录…</div></div>
        </div>`;
        $('goRun2').onclick = () => openApi('run.create');
        const data = await fetchList(`/api/runs?project_id=${state.selectedProject}&page=1&page_size=50`);
        if (!data) return;
        const items = data.items || [];
        if (!items.length) {
            $('runTableWrap').innerHTML = '<div class="empty-hint">还没有执行记录。先到「发起执行」勾选用例开始一次测试吧。</div>';
            return;
        }
        $('runTableWrap').innerHTML = `<table class="data-table">
            <thead><tr><th>批次</th><th>状态</th><th>用例数</th><th>通过</th><th>失败</th><th>阻塞</th><th>错误</th><th>时间</th><th>操作</th></tr></thead>
            <tbody>${items.map(r => `<tr>
                <td>#${r.id}</td>
                <td><span class="status-pill ${statusClass(r.status)}">${friendlyStatus(r.status)}</span></td>
                <td>${r.total}</td><td>${r.passed}</td><td>${r.failed}</td><td>${r.blocked}</td><td>${r.error}</td>
                <td>${esc((r.created_at || '').slice(0, 19).replace('T', ' '))}</td>
                <td><button class="link-btn" data-result="${r.id}">查看结果</button></td>
            </tr>`).join('')}</tbody></table>`;
        $('runTableWrap').querySelectorAll('[data-result]').forEach(b => {
            b.onclick = async () => {
                const runId = b.getAttribute('data-result');
                const res = await fetchList(`/api/runs/${runId}/results?project_id=${state.selectedProject}`);
                if (!res) return;
                const rows = [
                    ...(res.ui || []).map(x => ({ ...x, type: '界面用例' })),
                    ...(res.api || []).map(x => ({ ...x, type: '接口用例' }))
                ];
                const html = rows.length
                    ? `<table class="data-table"><thead><tr><th>用例编号</th><th>类型</th><th>状态</th><th>说明</th></tr></thead><tbody>
                       ${rows.map(x => `<tr><td>#${x.case_id}</td><td>${x.type}</td>
                       <td><span class="status-pill ${statusClass(x.status)}">${friendlyStatus(x.status)}</span></td>
                       <td>${esc(x.llm_comment || x.error_msg || '—')}</td></tr>`).join('')}
                       </tbody></table>`
                    : '<div class="empty-hint">该批次暂无用例结果</div>';
                showModal(`批次 #${runId} 的结果`, html);
            };
        });
    }

    async function renderReportList() {
        if (!requireProject()) return;
        const body = $('contentBody');
        body.innerHTML = `<div class="card">
            <div class="view-head"><div><h3>测试报告</h3><p>每次执行完成后，系统会自动在这里生成一份报告，可下载 Word / Markdown / 网页版。</p></div>
            <button class="btn" id="refreshReports">刷新列表</button></div>
            <div id="reportWrap"><div class="empty-hint">正在加载报告…</div></div>
        </div>`;
        $('refreshReports').onclick = renderReportList;
        const data = await fetchList(`/api/reports?project_id=${state.selectedProject}`);
        if (!data) return;
        const items = Array.isArray(data) ? data : (data.items || []);
        if (!items.length) {
            $('reportWrap').innerHTML = '<div class="empty-hint">暂无报告。发起一次执行后会自动生成。</div>';
            return;
        }
        $('reportWrap').innerHTML = `<table class="data-table">
            <thead><tr><th>报告名称</th><th>状态</th><th>生成时间</th><th>下载</th></tr></thead>
            <tbody>${items.map(r => `<tr>
                <td>${esc(r.name)}</td>
                <td><span class="status-pill ${statusClass(r.status)}">${friendlyStatus(r.status)}</span></td>
                <td>${esc((r.created_at || '').slice(0, 19).replace('T', ' '))}</td>
                <td><div class="report-links">
                    <button class="link-btn" data-report="${r.id}" data-fmt="docx">Word</button>
                    <button class="link-btn" data-report="${r.id}" data-fmt="md">Markdown</button>
                    <button class="link-btn" data-report="${r.id}" data-fmt="html">网页版</button>
                </div></td>
            </tr>`).join('')}</tbody></table>`;
        $('reportWrap').querySelectorAll('[data-report]').forEach(b => {
            b.onclick = async () => {
                try {
                    await API.download(`/api/reports/${b.getAttribute('data-report')}/download?project_id=${state.selectedProject}&format=${b.getAttribute('data-fmt')}`,
                        `测试报告.${b.getAttribute('data-fmt')}`);
                } catch (e) { toast(e.message, 'error'); }
            };
        });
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
