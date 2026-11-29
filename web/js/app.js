/* 平台前端主逻辑：表单化录入 + 字段化查看，不向普通用户展示原始 JSON */
(function () {
    'use strict';

    const $ = (id) => document.getElementById(id);
    const state = {
        currentView: 'workbench',
        currentApi: null,
        openSubs: {},
        projects: [],
        selectedProject: localStorage.getItem('atp_project') || '',
        attachedFiles: [],
        preselectCases: []
    };

    // 字段中文名称：用于所有查看界面与响应卡片
    const LABELS = {
        id:'编号', project_id:'所属项目', name:'名称', description:'说明', status:'状态',
        created_at:'创建时间', updated_at:'更新时间', code:'状态码', message:'提示信息', data:'数据',
        env_name:'环境名称', web_base_url:'网页地址', api_base_url:'接口地址', headless:'无界面运行',
        timeout:'超时时间（秒）', ssl_verify:'校验证书', proxy:'代理地址', remark:'备注',
        env_vars:'环境变量', extra_headers:'额外请求头', default_account:'默认账号',
        case_name:'用例名称', case_type:'用例类型', exec_engine:'执行引擎', expected:'预期结果',
        precondition:'前置条件', steps:'操作步骤', assertions:'接口断言', priority:'优先级',
        review_status:'评审状态', current_version:'当前版本', tags:'标签', source:'来源',
        depends_case_id:'依赖用例编号', requirement_id:'需求编号', scene_id:'场景编号', api_info_id:'接口编号',
        total:'用例总数', passed:'通过数', failed:'失败数', blocked:'阻塞数', error:'错误数或详情',
        env_id:'环境编号', suite_id:'套件编号', suite_type:'套件类型', case_ids:'用例编号列表',
        run_id:'执行批次编号', task_id:'任务编号', task_type:'任务类型', celery_id:'后台任务编号',
        title:'标题', assignee:'负责人', result_type:'结果类型', case_result_id:'关联结果编号',
        content_md:'报告正文', report_name:'报告名称', scope_type:'统计范围', scope_ids:'统计范围编号',
        export_formats:'导出格式', ambiguities:'待确认点', merged_content:'需求原文', input_type:'输入方式',
        page_desc:'页面描述', url:'地址', scene_name:'场景名称', screenshot_path:'截图路径',
        collection_id:'集合编号', api_id:'接口编号', method:'请求方法', path:'路径',
        headers:'请求头', query_params:'查询参数', body_type:'请求体类型', body_content:'请求体内容',
        stage:'使用阶段', provider:'服务商', model_name:'模型名称', api_key:'接口密钥',
        temperature:'温度', max_tokens:'最大输出字数', response_status:'响应状态码',
        response_body:'响应内容', request_url:'请求地址', request_headers:'请求头', request_body:'请求内容',
        response_time_ms:'响应耗时（毫秒）', assertion_detail:'断言明细', llm_comment:'分析说明',
        confidence:'置信度', actual:'实际结果', duration_ms:'耗时（毫秒）', screenshots:'截图记录',
        final_snapshot_path:'最终快照', step_index:'步骤序号', step_desc:'步骤说明', is_deleted:'已删除',
        deleted:'删除数量', api_count:'接口数量', version:'版本号', snapshot:'版本快照',
        change_note:'修改说明', decision:'评审结论', comment:'评审意见', log_path:'日志文件',
        started_at:'开始时间', finished_at:'结束时间', passed_count:'通过数量', failure_count:'失败数量',
        page:'页码', page_size:'每页条数', count:'数量', result:'执行结果', case_count:'生成用例数',
        mode:'生成方式', name_or_id:'名称', day:'日期', rate:'通过率', total_count:'总数',
        projectName:'项目名称', projectType:'项目类型', version:'版本', background:'项目背景',
        coreModules:'核心模块', techStack:'技术栈', testingScope:'测试范围', roles:'用户角色',
        environments:'运行环境', keyFeatures:'核心功能', features:'功能点',
        performanceRequirements:'性能要求', compatibilityRequirements:'兼容性要求',
        securityRequirements:'安全要求', riskAssessment:'风险评估', objectives:'测试目标',
        constraints:'约束条件', assumptions:'假设条件', dependencies:'依赖项', milestones:'里程碑'
    };
    const TYPE_LABELS = { ui:'界面用例', api:'接口用例', admin:'管理员', test_lead:'测试负责人',
        test_engineer:'测试工程师', enabled:'启用', disabled:'停用', pending:'待评审',
        generating:'生成中', approved:'已通过评审', rejected:'已驳回', queued:'排队中',
        running:'执行中', success:'已完成', succeeded:'已完成', partial:'部分通过',
        passed:'通过', failed:'失败', blocked:'阻塞', error:'错误', pending_review:'待人工复核',
        new:'新建', fixed:'已修复', retesting:'复测中', closed:'已关闭',
        smoke:'冒烟测试', regression:'回归测试', api_only:'仅接口', mixed:'混合',
        requirement_analysis:'需求分析', case_gen:'用例生成', scene_recognize:'场景识别',
        api_case_gen:'接口用例生成', api_assert:'接口断言', ui_assert:'界面结果判定',
        failure_analysis:'失败分析', report_gen:'报告生成' };
    const DOWNLOAD_APIS = new Set(['report.download', 'run.downloadShot']);
    const STATUS_KEYS = new Set(['status','review_status','decision','result_type']);
    const DATE_KEYS = new Set(['created_at','updated_at','started_at','finished_at']);
    const LONG_TEXT_KEYS = new Set(['content_md','merged_content','response_body','actual','llm_comment','description','expected']);

    function esc(s) {
        return String(s == null ? '' : s).replace(/[&<>"']/g, c =>
            ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    }
    function label(key) { return LABELS[key] || TYPE_LABELS[key] || key; }
    function friendlyType(t) { return TYPE_LABELS[t] || t || '—'; }
    function friendlyStatus(s) { return TYPE_LABELS[s] || s || '—'; }
    function statusClass(s) {
        if (['success','succeeded','passed','approved','enabled','fixed','closed'].includes(s)) return 'ok';
        if (['failed','error','rejected'].includes(s)) return 'bad';
        if (['blocked','partial','pending','pending_review','queued','generating','new','retesting'].includes(s)) return 'warn';
        return '';
    }
    function formatDate(v) {
        const s = String(v);
        return /^\d{4}-\d{2}-\d{2}T/.test(s) ? s.slice(0,19).replace('T',' ') : s;
    }

    // ---------- 字段化展示：任何对象/数组都渲染为字段卡片或表格，不出现原始 JSON ----------
    function valueHtml(value, key, compact) {
        if (value == null || value === '') return '<span class="field-empty">—</span>';
        if (compact && (Array.isArray(value) || (typeof value === 'object' && !(value instanceof Date)))) {
            const chips = Array.isArray(value)
                ? value.slice(0, 8).map(v => (v && typeof v === 'object') ? '结构化项' : String(v))
                : Object.keys(value).slice(0, 8).map(k => `${label(k)}：${(value[k] && typeof value[k] === 'object') ? '…' : String(value[k] == null ? '' : value[k]).slice(0, 60)}`);
            return `<div class="chips">${chips.map(c => `<span class="chip">${esc(c)}</span>`).join('')}</div>`;
        }
        if (typeof value === 'boolean') return `<span class="field-bool">${value ? '是' : '否'}</span>`;
        if (['headless','ssl_verify','is_deleted'].includes(key) && (value === 0 || value === 1)) {
            return `<span class="field-bool">${value === 1 ? '是' : '否'}</span>`;
        }
        if (STATUS_KEYS.has(key) || (key === 'status' && TYPE_LABELS[value])) {
            return `<span class="status-pill ${statusClass(value)}">${esc(friendlyStatus(value))}</span>`;
        }
        if (DATE_KEYS.has(key)) return esc(formatDate(value));
        if (typeof value === 'number') return esc(String(value));
        if (typeof value === 'string') {
            const t = value.trim();
            if (t.startsWith('{') || t.startsWith('[')) {
                try { return valueHtml(JSON.parse(t), key, compact); } catch (e) {
                    const pairs = [...t.matchAll(/"([^"{}[\]]{1,40})"\s*:\s*("([^"\\]*)"|(-?\d+(?:\.\d+)?|true|false|null))/g)]
                        .map(m => `${m[1]}：${m[3] != null ? m[3] : m[4]}`).slice(0, 30);
                    if (pairs.length) {
                        return `<div class="chips">${pairs.map(p => `<span class="chip">${esc(p)}</span>`).join('')}</div>`;
                    }
                    return `<span class="field-empty">结构化内容（已在详情中拆分展示）</span>`;
                }
            }
            if (compact && t.length > 120) return esc(t.slice(0, 120) + '…');
            if (LONG_TEXT_KEYS.has(key) || t.length > 180) {
                return `<div class="field-long" title="${esc(t)}">${esc(t)}</div>`;
            }
            if (/^https?:\/\//.test(t)) return `<a href="${esc(t)}" target="_blank" rel="noopener">${esc(t)}</a>`;
            return esc(t);
        }
        if (Array.isArray(value)) {
            if (!value.length) return '<span class="field-empty">—</span>';
            if (value.every(v => typeof v !== 'object' || v == null)) {
                return `<div class="chips">${value.map(v => `<span class="chip">${esc(friendlyStatus(v))}</span>`).join('')}</div>`;
            }
            return dataTable(value);
        }
        if (typeof value === 'object') return fieldRows(value);
        return esc(String(value));
    }

    function fieldRows(obj) {
        return `<div class="field-rows">${Object.keys(obj).map(k =>
            `<div class="field-row"><div class="field-label">${esc(label(k))}</div>
             <div class="field-value">${valueHtml(obj[k], k)}</div></div>`).join('')}</div>`;
    }

    function dataTable(items) {
        if (!Array.isArray(items) || !items.length) return '<div class="empty-hint">暂无数据</div>';
        const keys = [];
        items.slice(0, 20).forEach(it => {
            if (it && typeof it === 'object') Object.keys(it).forEach(k => { if (!keys.includes(k)) keys.push(k); });
        });
        const cols = keys.slice(0, 9);
        return `<div class="table-scroll"><table class="data-table"><thead><tr>
            ${cols.map(k => `<th>${esc(label(k))}</th>`).join('')}
            </tr></thead><tbody>${items.map(it => `<tr>${cols.map(k => {
                const v = it && typeof it === 'object' ? it[k] : undefined;
                const html = valueHtml(v, k, true);
                return `<td class="${String(html).length > 220 ? 'cell-clamp' : ''}">${html}</td>`;
            }).join('')}</tr>`).join('')}</tbody></table></div>`;
    }

    function renderData(data) {
        if (data == null) return '<div class="empty-hint">没有返回数据</div>';
        if (Array.isArray(data)) return dataTable(data);
        if (typeof data === 'object') {
            if (Array.isArray(data.items)) {
                return `<div class="field-rows">
                    <div class="field-row"><div class="field-label">共 ${esc(data.total ?? data.items.length)} 条</div><div class="field-value"></div></div>
                </div>` + dataTable(data.items);
            }
            return fieldRows(data);
        }
        return `<div class="field-rows"><div class="field-row"><div class="field-value">${esc(String(data))}</div></div></div>`;
    }

    function renderResponse(body, httpStatus) {
        if (!body) return '<div class="empty-hint">没有响应内容</div>';
        const success = body.code === 0;
        const banner = `<div class="response-banner ${success ? 'ok' : 'bad'}">
            ${success ? '操作成功' : '操作失败：' + esc(body.message || '请检查填写内容')}
            <span class="muted">HTTP ${httpStatus}</span></div>`;
        return banner + renderData(body.data);
    }

    function toast(msg, type) {
        const t = $('toast');
        t.textContent = msg;
        t.className = 'toast show' + (type ? ' ' + type : '');
        clearTimeout(t._timer);
        t._timer = setTimeout(() => { t.className = 'toast'; }, 3200);
    }

    function showLogin() { $('loginMask').classList.remove('hidden'); }
    function hideLogin() { $('loginMask').classList.add('hidden'); }
    function showModal(title, html, wide) {
        $('genericTitle').textContent = title;
        $('genericBody').innerHTML = html;
        const modal = $('genericMask').querySelector('.modal');
        modal.classList.toggle('wide', !!wide);
        $('genericMask').classList.remove('hidden');
    }
    function hideModal() { $('genericMask').classList.add('hidden'); }
    function showDetail(title, data) { showModal(title, renderData(data), true); }
    function confirmAction(title, message, onConfirm) {
        showModal(title, `<p style="line-height:1.8;margin-bottom:20px">${esc(message)}</p>
            <div class="modal-actions"><button class="btn btn-danger" id="confirmYes">确认</button>
            <button class="btn" id="confirmNo">取消</button></div>`);
        $('confirmYes').onclick = async () => { hideModal(); await onConfirm(); };
        $('confirmNo').onclick = hideModal;
    }

    // ---------- 登录与项目 ----------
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

    async function loadProjects() {
        const r = await API.get('/api/projects?page=1&page_size=200');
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
        if (!state.selectedProject) { toast('请先在顶部选择或新建项目', 'error'); return false; }
        return true;
    }

    // ---------- 左侧导航 ----------
    // 大类 → 可选子层级 → 具体功能。state.openSubs 记录展开的子层级。
    function renderNav() {
        const nav = $('navList');
        const wb = REGISTRY.workbench;
        let html = `<div class="nav-group">
            <button class="nav-item ${state.currentView === 'workbench' ? 'active' : ''}" data-view="workbench">
                <span class="nav-icon">${wb.icon}</span><span class="nav-label">${wb.name}</span>
            </button></div>`;
        REGISTRY.groups.forEach(g => {
            const isOpen = state.currentView === g.key;
            const childApis = (g.apis || []).map(a =>
                `<button class="nav-child ${state.currentApi === a.key ? 'active' : ''}" data-api="${a.key}" data-group="${g.key}">${a.name}</button>`).join('');
            const subs = (g.subgroups || []).map(sg => {
                const subOpen = !!(state.openSubs && state.openSubs[sg.key]) || !!findApiInGroup(g, sg, state.currentApi);
                const subApis = sg.apis.map(a =>
                    `<button class="nav-child ${state.currentApi === a.key ? 'active' : ''}" data-api="${a.key}" data-group="${g.key}">${a.name}</button>`).join('');
                return `<div class="nav-subitem">
                    <button class="nav-item nav-sub-toggle ${subOpen ? 'open' : ''}" data-sub="${sg.key}">
                        <span class="nav-label">${sg.name}</span><span class="nav-arrow">▶</span>
                    </button>
                    <div class="nav-children ${subOpen ? 'show' : ''}" id="children-${sg.key}">${subApis}</div>
                </div>`;
            }).join('');
            html += `<div class="nav-group">
                <button class="nav-item ${isOpen ? 'open' : ''}" data-group="${g.key}">
                    <span class="nav-icon">${g.icon}</span><span class="nav-label">${g.name}</span>
                    <span class="nav-arrow">▶</span>
                </button>
                <div class="nav-children ${isOpen ? 'show' : ''}" id="children-${g.key}">
                    ${childApis}${subs}
                </div>
            </div>`;
        });
        nav.innerHTML = html;
        nav.querySelectorAll('[data-view="workbench"]').forEach(b => b.onclick = () => {
            state.currentView = 'workbench'; state.currentApi = null; state.currentSubDesc = '';
            renderNav(); renderWorkbench(); setHeader('AI 指令工作台', wb.desc);
        });
        nav.querySelectorAll('[data-group]').forEach(b => b.onclick = () => {
            const key = b.getAttribute('data-group');
            const group = REGISTRY.groups.find(g => g.key === key);
            const wasOpen = b.classList.contains('open');
            state.currentView = key; state.currentApi = null; state.currentSubDesc = '';
            state.openSubs = {};
            renderNav();
            if (!wasOpen) { const el = $('children-' + key); if (el) el.classList.add('show'); b.classList.add('open'); }
            if (key === 'projects') renderProjectList();
            else if (key === 'cases') renderCaseList();
            else if (key === 'reports') renderReportList();
            else $('contentBody').innerHTML = `<div class="card"><div class="view-head"><div>
                <h3>${group.name}</h3><p>${group.desc || ''}</p></div></div>
                <div class="empty-hint">请从左侧选择一个具体功能。</div></div>`;
            setHeader(group.name, group.desc || '点击子项使用');
        });
        nav.querySelectorAll('[data-sub]').forEach(b => b.onclick = (e) => {
            e.stopPropagation();
            const subKey = b.getAttribute('data-sub');
            if (!state.openSubs) state.openSubs = {};
            state.openSubs[subKey] = !state.openSubs[subKey];
            renderNav();
        });
        nav.querySelectorAll('[data-api]').forEach(b => b.onclick = () => openApi(b.getAttribute('data-api')));
    }
    function findApiInGroup(g, sg, key) { return !!sg.apis.find(x => x.key === key); }

    function openApi(key) {
        const found = findApi(key);
        if (!found) return;
        state.currentView = found.group.key;
        state.currentApi = key;
        state.openSubs = state.openSubs || {};
        if (found.subgroup) state.openSubs[found.subgroup.key] = true;
        renderNav();
        state.currentSubDesc = found.subgroup ? found.subgroup.desc : '';
        if (CUSTOM_VIEWS[key]) { CUSTOM_VIEWS[key](); setHeader(found.api.name, found.api.desc); }
        else { renderApiPanel(found.api); setHeader(found.api.name, found.api.desc); }
    }
    function findApi(key) {
        for (const g of REGISTRY.groups) {
            const a = g.apis.find(x => x.key === key);
            if (a) return { group:g, subgroup:null, api:a };
            for (const sg of (g.subgroups || [])) {
                const sa = sg.apis.find(x => x.key === key);
                if (sa) return { group:g, subgroup:sg, api:sa };
            }
        }
        return null;
    }
    function setHeader(title, desc) { $('pageTitle').textContent = title; $('pageDesc').textContent = desc; }

    // ---------- AI 指令工作台 ----------
    function renderWorkbench() {
        $('contentBody').innerHTML = `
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
                    <div class="chat-empty"><div class="big-icon">✦</div><div>输入指令或上传文档开始吧</div></div>
                </div>
                <div class="chat-composer">
                    <div class="composer-box">
                        <textarea class="composer-input" id="chatInput" placeholder="输入你的指令，例如：根据以下需求生成测试用例…（Ctrl+Enter 发送）"></textarea>
                        <div class="attached-list" id="attachedList"></div>
                        <div class="composer-bar">
                            <div class="composer-tools">
                                <button class="btn-attach" id="btnAttach">＋ 添加附件</button>
                                <span class="attach-hint">支持 Excel(.xlsx) / Word(.docx) / PDF / TXT / MD / CSV，单个不超过 20MB</span>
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
        for (let i = 0; i < 30; i++) {
            await new Promise(r => setTimeout(r, 2000));
            const r = await API.getTask(state.selectedProject, taskId);
            if (!r.ok || !r.body || r.body.code !== 0) continue;
            const t = r.body.data || {};
            const status = t.status;
            if (status === 'success' || status === 'succeeded' || status === 'completed') {
                let result = t.result;
                if (typeof result === 'string') { try { result = JSON.parse(result); } catch (e) {} }
                const ambiguities = result && Array.isArray(result.ambiguities) ? result.ambiguities.join('；') : '';
                const noKey = ambiguities.includes('请配置 LLM_API_KEY') || ambiguities.includes('未配置模型密钥');
                const cnt = result && typeof result === 'object'
                    ? (result.case_count ?? result.count ?? (Array.isArray(result.cases) ? result.cases.length : null)) : null;
                const mode = result && result.mode ? result.mode : '';
                let summary;
                if (cnt > 0) {
                    if (mode === '本地规则生成' || ambiguities.includes('本地规则生成')) {
                        summary = `⚠️ 已生成 ${cnt} 条用例（本地规则生成，未调用 AI 模型），建议人工复核。\n下一步：左侧「测试用例 → 用例列表」里核对内容并评审通过，再点「一键执行」。列表右上角可导出 Excel。`;
                    } else {
                        summary = `✅ 生成完成，共 ${cnt} 条测试用例，已同步到「测试用例 → 用例列表」。\n下一步：评审通过后点「一键执行」，列表右上角可导出 Excel。`;
                    }
                } else if (noKey) {
                    summary = '⚠️ 任务已执行完成，但未配置 AI 模型密钥，本次没有生成用例。\n请在项目根目录的 .env 文件中填写 LLM_API_KEY 后重新发送指令。';
                } else if (cnt === 0) {
                    summary = '任务已执行完成，但本次没有生成用例。请检查需求内容是否足够具体，或配置 AI 模型密钥后重试。';
                } else {
                    summary = '生成任务已完成。可到「需求与场景 → 查询生成任务」查看结果明细。';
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

    // ---------- 表单化录入：所有字段均由注册表驱动，无 JSON 输入框 ----------
    function paramInput(p) {
        const req = p.req ? '<span class="req">*</span>' : '';
        const hint = p.hint ? `<span class="hint">${esc(p.hint)}</span>` : '';
        let input = '';
        if (p.type === 'select') {
            input = `<select data-param="${p.n}" data-in="${p.in}">
                ${(p.options || []).map(o => `<option value="${esc(o)}" ${String(o) === String(p.default) ? 'selected' : ''}>${esc((p.labels && p.labels[o]) || o || '（全部）')}</option>`).join('')}
            </select>`;
        } else if (p.type === 'checkbox') {
            input = `<label class="switch-line"><input type="checkbox" data-param="${p.n}" data-in="${p.in}" data-type="bool"
                ${p.default ? 'checked' : ''}> ${p.default ? '是' : '否'}</label>`;
        } else if (p.type === 'multiSelect') {
            input = `<div class="check-group" data-multiselect="${p.n}">${(p.options || []).map(o =>
                `<label><input type="checkbox" value="${esc(o)}" ${(p.default || []).includes(o) ? 'checked' : ''}> ${esc((p.labels && p.labels[o]) || o)}</label>`).join('')}</div>`;
        } else if (p.type === 'kv') {
            input = `<div class="kv-editor" data-kv="${p.n}">
                <div class="kv-row kv-head"><span>键</span><span>值</span><span></span></div>
                <div class="kv-rows"></div>
                <button type="button" class="link-btn add-kv">＋ 添加一行</button>
            </div>`;
        } else if (p.type === 'lines' || p.type === 'ints') {
            input = `<textarea data-param="${p.n}" data-in="${p.in}" data-type="${p.type}" placeholder="每行填写一项"></textarea>`;
        } else if (p.type === 'steps') {
            input = `<div class="step-editor" data-steps="${p.n}">
                <div class="step-rows"><div class="step-row">
                    <input class="step-text" placeholder="操作说明，例如：点击登录按钮">
                    <input class="step-target" placeholder="地址或定位（可选）">
                    <button type="button" class="link-btn remove-step">移除</button>
                </div></div>
                <button type="button" class="link-btn add-step">＋ 添加步骤</button>
            </div>`;
        } else if (p.type === 'assertions') {
            input = `<div class="assert-editor" data-asserts="${p.n}">
                <div class="assert-head"><span>断言类型</span><span>字段路径</span><span>期望值</span></div>
                <div class="assert-rows"><div class="assert-row">
                    <select class="a-type"><option value="status_code">响应状态码</option><option value="field_exists">字段存在</option>
                        <option value="equals">等于</option><option value="contains">包含</option><option value="length">长度</option>
                        <option value="type">类型</option><option value="regex">正则匹配</option></select>
                    <input class="a-path" placeholder="例如：data.token">
                    <input class="a-expect" placeholder="期望值">
                    <input class="a-pattern" placeholder="正则表达式（可选）">
                </div></div>
                <button type="button" class="link-btn add-assert">＋ 添加断言</button>
            </div>`;
        } else if (p.type === 'caseMulti') {
            input = `<div class="case-picker" data-casepick="${p.n}"><div class="empty-hint small">正在加载用例…</div></div>`;
        } else if (p.type === 'resultSelect') {
            input = `<select data-param="${p.n}" data-in="${p.in}" data-type="result"><option value="">正在加载测试结果…</option></select>`;
        } else if (p.type === 'textarea') {
            input = `<textarea data-param="${p.n}" data-in="${p.in}" placeholder="${esc(p.placeholder || '请输入')}">${esc(p.default || '')}</textarea>`;
        } else {
            input = `<input type="${p.type === 'password' ? 'password' : (p.type === 'number' ? 'number' : 'text')}"
                data-param="${p.n}" data-in="${p.in}" ${p.type === 'number' ? 'step="any"' : ''}
                placeholder="${esc(p.placeholder || '')}" value="${esc(p.default == null ? '' : p.default)}">`;
        }
        const full = ['textarea','kv','steps','assertions','caseMulti','lines','ints','multiSelect'].includes(p.type);
        return `<div class="form-group ${full ? 'full' : ''}"><label>${esc(p.label)}${req}</label>${input}${hint}</div>`;
    }

    function buildForm(api, initial) {
        const initialMap = initial || {};
        const html = (api.params || []).filter(p => p.n !== 'project_id')
            .map(p => (initialMap[p.n] !== undefined && p.in === 'path')
                ? `<input type="hidden" data-param="${p.n}" data-in="path" value="${esc(initialMap[p.n])}">`
                : paramInput(p)).join('');
        const container = document.createElement('div');
        container.className = 'form-grid';
        container.innerHTML = html || '<div class="empty-hint small">此功能无需填写内容</div>';
        Object.keys(initialMap).forEach(k => {
            const el = container.querySelector(`[data-param="${k}"]`);
            if (el && el.type !== 'checkbox') el.value = initialMap[k];
        });
        // 动态控件绑定
        container.querySelectorAll('[data-kv]').forEach(box => {
            box.querySelector('.add-kv').onclick = () => addKvRow(box, {}, false);
            const data = initialMap[box.getAttribute('data-kv')];
            if (data && typeof data === 'object') Object.keys(data).forEach(k => addKvRow(box, {k, v:data[k]}, false));
            if (!box.querySelector('.kv-row:not(.kv-head)')) addKvRow(box, {}, false);
        });
        container.querySelectorAll('[data-steps]').forEach(box => {
            box.querySelector('.add-step').onclick = () => addStepRow(box, {}, false);
            box.querySelector('.remove-step').onclick = (e) => {
                const rows = box.querySelectorAll('.step-row');
                if (rows.length > 1) e.target.closest('.step-row').remove();
            };
            const steps = initialMap[box.getAttribute('data-steps')];
            if (Array.isArray(steps) && steps.length) {
                box.querySelector('.step-rows').innerHTML = '';
                steps.forEach(s => addStepRow(box, s, false));
            }
        });
        container.querySelectorAll('[data-asserts]').forEach(box => {
            box.querySelector('.add-assert').onclick = () => addAssertRow(box, {}, false);
            const asserts = initialMap[box.getAttribute('data-asserts')];
            if (Array.isArray(asserts) && asserts.length) {
                box.querySelector('.assert-rows').innerHTML = '';
                asserts.forEach(a => addAssertRow(box, a, false));
            }
        });
        container.querySelectorAll('[data-casepick]').forEach(box => loadCasePicker(box, initialMap[box.getAttribute('data-casepick')] || []));
        container.querySelectorAll('[data-type="result"]').forEach(sel => loadResultPicker(sel, initialMap[sel.getAttribute('data-param')]));
        return container;
    }

    function addKvRow(box, item, focus) {
        const row = document.createElement('div');
        row.className = 'kv-row';
        row.innerHTML = `<input class="kv-k" placeholder="键" value="${esc(item.k || '')}">
            <input class="kv-v" placeholder="值" value="${esc(item.v == null ? '' : item.v)}">
            <button type="button" class="link-btn remove-kv">移除</button>`;
        row.querySelector('.remove-kv').onclick = () => row.remove();
        box.querySelector('.kv-rows').appendChild(row);
        if (focus) row.querySelector('.kv-k').focus();
    }
    function addStepRow(box, item, focus) {
        const row = document.createElement('div');
        row.className = 'step-row';
        row.innerHTML = `<input class="step-text" placeholder="操作说明，例如：点击登录按钮" value="${esc(item.step || '')}">
            <input class="step-target" placeholder="地址或定位（可选）" value="${esc(item.url || '')}">
            <button type="button" class="link-btn remove-step">移除</button>`;
        row.querySelector('.remove-step').onclick = () => {
            const rows = box.querySelectorAll('.step-row');
            if (rows.length > 1) row.remove();
        };
        box.querySelector('.step-rows').appendChild(row);
        if (focus) row.querySelector('.step-text').focus();
    }
    function addAssertRow(box, item, focus) {
        const row = document.createElement('div');
        row.className = 'assert-row';
        const types = ['status_code','field_exists','equals','contains','length','type','regex'];
        const labelsMap = {status_code:'响应状态码',field_exists:'字段存在',equals:'等于',contains:'包含',length:'长度',type:'类型',regex:'正则匹配'};
        row.innerHTML = `<select class="a-type">${types.map(t => `<option value="${t}" ${t === item.type ? 'selected' : ''}>${labelsMap[t]}</option>`).join('')}</select>
            <input class="a-path" placeholder="例如：data.token" value="${esc(item.path || '')}">
            <input class="a-expect" placeholder="期望值" value="${esc(item.expect == null ? '' : item.expect)}">
            <input class="a-pattern" placeholder="正则表达式（可选）" value="${esc(item.pattern || '')}">
            <button type="button" class="link-btn remove-assert">移除</button>`;
        row.querySelector('.remove-assert').onclick = () => row.remove();
        box.querySelector('.assert-rows').appendChild(row);
        if (focus) row.querySelector('.a-path').focus();
    }

    async function loadCasePicker(box, selected) {
        const r = await API.get(`/api/projects/${state.selectedProject}/cases?page=1&page_size=200`);
        const items = (r.ok && r.body && r.body.code === 0 && r.body.data.items) || [];
        if (!items.length) { box.innerHTML = '<div class="empty-hint small">当前项目还没有用例</div>'; return; }
        const sel = (selected || []).map(Number);
        box.innerHTML = `<div class="case-check-list">${items.map(c =>
            `<label><input type="checkbox" value="${c.id}" ${sel.includes(c.id) ? 'checked' : ''}> ${esc(c.case_name)}</label>`).join('')}</div>`;
    }
    async function loadResultPicker(sel, selected) {
        const r = await API.get(`/api/runs?project_id=${state.selectedProject}&page=1&page_size=20`);
        const runs = (r.ok && r.body && r.body.code === 0 && r.body.data.items) || [];
        let rows = [];
        for (const run of runs.slice(0, 10)) {
            const res = await API.get(`/api/runs/${run.id}/results?project_id=${state.selectedProject}`);
            if (!res.ok || res.body.code !== 0) continue;
            (res.body.data.ui || []).forEach(x => rows.push({id:x.id, type:'ui', label:`批次 #${run.id} · 界面用例 #${x.case_id}（${friendlyStatus(x.status)}）`}));
            (res.body.data.api || []).forEach(x => rows.push({id:x.id, type:'api', label:`批次 #${run.id} · 接口用例 #${x.case_id}（${friendlyStatus(x.status)}）`}));
        }
        if (!rows.length) { sel.innerHTML = '<option value="">暂无测试结果，请先发起执行</option>'; return; }
        sel.innerHTML = '<option value="">请选择测试结果</option>' + rows.map(x => {
            const val = `${x.id}|${x.type}`;
            const isSel = String(selected) === val || String(selected) === String(x.id);
            return `<option value="${val}" ${isSel ? 'selected' : ''}>${esc(x.label)}</option>`;
        }).join('');
    }

    function collectForm(api, root) {
        let path = api.path;
        const query = { project_id: state.selectedProject };
        const body = {};
        let missing = null;
        for (const p of (api.params || [])) {
            if (p.n === 'project_id') continue;
            if (p.in === 'path' && root.querySelector(`[data-param="${p.n}"]`) === null) continue;
            let value;
            if (p.type === 'kv') {
                const box = root.querySelector(`[data-kv="${p.n}"]`);
                value = {};
                if (box) box.querySelectorAll('.kv-row:not(.kv-head)').forEach(row => {
                    const k = row.querySelector('.kv-k').value.trim();
                    if (k) value[k] = row.querySelector('.kv-v').value;
                });
            } else if (p.type === 'multiSelect') {
                const box = root.querySelector(`[data-multiselect="${p.n}"]`);
                value = box ? Array.from(box.querySelectorAll('input:checked')).map(i => i.value) : [];
            } else if (p.type === 'lines' || p.type === 'ints') {
                const el = root.querySelector(`[data-param="${p.n}"]`);
                const lines = el ? el.value.split('\n').map(s => s.trim()).filter(Boolean) : [];
                value = p.type === 'ints' ? lines.map(n => Number(n)).filter(n => !isNaN(n)) : lines;
            } else if (p.type === 'steps') {
                const box = root.querySelector(`[data-steps="${p.n}"]`);
                value = [];
                if (box) box.querySelectorAll('.step-row').forEach(row => {
                    const step = row.querySelector('.step-text').value.trim();
                    const url = row.querySelector('.step-target').value.trim();
                    if (step || url) {
                        const obj = { step: step || url };
                        if (url) obj.url = url;
                        value.push(obj);
                    }
                });
            } else if (p.type === 'assertions') {
                const box = root.querySelector(`[data-asserts="${p.n}"]`);
                value = [];
                if (box) box.querySelectorAll('.assert-row').forEach(row => {
                    const type = row.querySelector('.a-type').value;
                    if (!type) return;
                    const obj = { type };
                    const pathVal = row.querySelector('.a-path').value.trim();
                    const expect = row.querySelector('.a-expect').value.trim();
                    const pattern = row.querySelector('.a-pattern').value.trim();
                    if (pathVal) obj.path = pathVal;
                    if (expect !== '') obj.expect = isNaN(Number(expect)) ? expect : Number(expect);
                    if (pattern) obj.pattern = pattern;
                    if (pathVal || expect || pattern || type === 'status_code') value.push(obj);
                });
            } else if (p.type === 'caseMulti') {
                const box = root.querySelector(`[data-casepick="${p.n}"]`);
                value = box ? Array.from(box.querySelectorAll('input:checked')).map(i => Number(i.value)) : [];
            } else {
                const el = root.querySelector(`[data-param="${p.n}"]`);
                if (!el) continue;
                value = el.type === 'checkbox' ? el.checked : el.value.trim();
                if (el.getAttribute('data-type') === 'result' && value) {
                    const [cid, rt] = value.split('|');
                    body.case_result_id = Number(cid);
                    body.result_type = rt;
                    continue;
                }
                if (p.type === 'number' && value !== '') value = Number(value);
                if (p.type === 'select' && /^-?\d+(\.\d+)?$/.test(String(value))) value = Number(value);
            }
            const empty = value === '' || value == null || (Array.isArray(value) && !value.length) ||
                (typeof value === 'object' && !Array.isArray(value) && !Object.keys(value).length);
            if (p.req && empty) missing = missing || p.label;
            if (empty && !['checkbox','multiSelect'].includes(p.type)) continue;
            if (p.in === 'path') {
                const parts = { project_id: state.selectedProject };
                parts[p.n] = value;
                Object.keys(parts).forEach(k => { path = path.replace('{' + k + '}', encodeURIComponent(parts[k])); });
            } else if (p.in === 'query') {
                if (p.n !== 'project_id') query[p.n] = value;
            } else if (p.map === 'caseIdsToItems') {
                body[p.n] = (value || []).map((cid, i) => ({ case_id: Number(cid), sort_order: i + 1 }));
            } else {
                body[p.n] = value;
            }
        }
        if (path.includes('{project_id}')) path = path.replace('{project_id}', encodeURIComponent(state.selectedProject || ''));
        else if (state.selectedProject && query.project_id === undefined && !path.startsWith('/api/auth')) {
            query.project_id = state.selectedProject;
        }
        return { path, query, body, missing };
    }

    async function submitForm(api, root) {
        if (api.path.includes('{project_id}') && !state.selectedProject) {
            toast('请先在顶部选择项目', 'error');
            return null;
        }
        const built = collectForm(api, root);
        if (built.missing) { toast('请填写：' + built.missing, 'error'); return null; }
        const qs = Object.keys(built.query).map(k => encodeURIComponent(k) + '=' + encodeURIComponent(built.query[k])).join('&');
        const url = built.path + (qs ? '?' + qs : '');
        if (DOWNLOAD_APIS.has(api.key)) {
            try {
                const ext = api.key === 'report.download' ? 'docx' : 'png';
                await API.download(url, `下载文件.${ext}`);
                toast('文件已开始下载', 'success');
            } catch (e) { toast(e.message, 'error'); }
            return null;
        }
        let r;
        switch (api.method) {
            case 'POST': r = await API.post(url, built.body); break;
            case 'PUT': r = await API.put(url, built.body); break;
            case 'DELETE': r = await API.del(url); break;
            default: r = await API.get(url);
        }
        const box = $('responseBox');
        if (box) {
            box.classList.remove('hidden');
            $('statusBadge').textContent = 'HTTP ' + r.status;
            $('statusBadge').className = 'status-badge ' + (r.ok ? 'status-ok' : 'status-err');
            $('responseBody').innerHTML = renderResponse(r.body, r.status);
        }
        if (!r.ok || !r.body || r.body.code !== 0) {
            toast((r.body && r.body.message) || '操作失败', 'error');
            return null;
        }
        return r.body.data;
    }

    function renderApiPanel(api) {
        const form = buildForm(api);
        const tip = state.currentSubDesc
            ? `<div class="tip-card"><span class="tip-icon">i</span><div>${esc(state.currentSubDesc)}</div></div>` : '';
        $('contentBody').innerHTML = `<div class="card">
            <div class="view-head"><div><h3>${esc(api.name)}</h3><p>${esc(api.desc)}</p></div></div>
            ${tip}
            ${form.outerHTML}
            <div class="panel-actions">
                <button class="btn btn-primary" id="btnCall">${api.method === 'GET' ? '查询' : '提交'}</button>
                <button class="btn" id="btnClear">清空结果</button>
            </div>
            <div class="response-box hidden" id="responseBox">
                <div class="response-head"><span>操作结果</span><span class="status-badge" id="statusBadge"></span></div>
                <div class="response-body" id="responseBody"></div>
            </div>
        </div>`;
        rebuildFormEvents(api, form, $('contentBody').querySelector('.form-grid'));
        $('btnCall').onclick = () => submitForm(api, $('contentBody'));
        $('btnClear').onclick = () => $('responseBox').classList.add('hidden');
    }

    // buildForm 生成的 DOM 被序列化后事件会丢失，此处按参数类型重新绑定
    function rebuildFormEvents(api, form, root) {
        root.querySelectorAll('[data-kv]').forEach(box => {
            const add = box.querySelector('.add-kv');
            if (add) {
                add.onclick = () => addKvRow(box, {}, true);
                const rows = box.querySelectorAll('.kv-row:not(.kv-head)');
                rows.forEach(row => {
                    if (row.querySelector('.remove-kv')) return;
                    const btn = document.createElement('button');
                    btn.type = 'button'; btn.className = 'link-btn remove-kv'; btn.textContent = '移除';
                    btn.onclick = () => row.remove();
                    row.appendChild(btn);
                });
            }
        });
        root.querySelectorAll('[data-steps]').forEach(box => {
            const add = box.querySelector('.add-step');
            if (add) {
                add.onclick = () => addStepRow(box, {}, true);
                box.querySelectorAll('.step-row').forEach(row => {
                    if (!row.querySelector('.remove-step')) {
                        const btn = document.createElement('button');
                        btn.type = 'button'; btn.className = 'link-btn remove-step'; btn.textContent = '移除';
                        btn.onclick = () => {
                            const rows = box.querySelectorAll('.step-row');
                            if (rows.length > 1) row.remove();
                        };
                        row.appendChild(btn);
                    }
                });
            }
        });
        root.querySelectorAll('[data-asserts]').forEach(box => {
            const add = box.querySelector('.add-assert');
            if (add) {
                add.onclick = () => addAssertRow(box, {}, true);
                box.querySelectorAll('.assert-row').forEach(row => {
                    if (!row.querySelector('.remove-assert')) {
                        const btn = document.createElement('button');
                        btn.type = 'button'; btn.className = 'link-btn remove-assert'; btn.textContent = '移除';
                        btn.onclick = () => row.remove();
                        row.appendChild(btn);
                    }
                });
            }
        });
        root.querySelectorAll('[data-casepick]').forEach(box => loadCasePicker(box, []));
        root.querySelectorAll('[data-type="result"]').forEach(sel => loadResultPicker(sel));
    }

    function openFormModal(apiKey, opts) {
        const found = findApi(apiKey);
        if (!found) return;
        const api = found.api;
        const form = buildForm(api, opts.initial || {});
        showModal(opts.title || api.name, `${form.outerHTML}
            <div class="modal-actions"><button class="btn btn-primary" id="modalSave">保存</button>
            <button class="btn" id="modalCancel">取消</button></div>`, true);
        rebuildFormEvents(api, form, $('genericBody').querySelector('.form-grid'));
        $('modalCancel').onclick = hideModal;
        $('modalSave').onclick = async () => {
            const data = await submitForm(api, $('genericBody'));
            if (data !== null) { hideModal(); toast('保存成功', 'success'); if (opts.onDone) await opts.onDone(data); }
        };
    }

    // ---------- 定制表单页面 ----------
    async function fetchList(path) {
        const r = await API.get(path);
        if (!r.ok || !r.body || r.body.code !== 0) {
            toast((r.body && r.body.message) || '加载失败', 'error');
            return null;
        }
        return r.body.data;
    }

    const CUSTOM_VIEWS = {
        'proj.list': renderProjectList,
        'proj.envs': renderEnvList,
        'case.list': renderCaseList,
        'case.create': renderApiPanel.bind(null, findApi('case.create').api),
        'case.delete': renderCaseDelete,
        'run.create': renderRunCreate,
        'run.list': renderRunList,
        'defect.list': renderDefectList,
        'report.list': renderReportList
    };

    async function renderProjectList() {
        const data = await fetchList('/api/projects?page=1&page_size=200');
        if (!data) return;
        const items = data.items || [];
        $('contentBody').innerHTML = `<div class="card">
            <div class="view-head"><div><h3>项目列表</h3><p>在这里新建、查看和修改项目。项目名称是唯一的。</p></div>
            <button class="btn btn-primary" id="newProject">＋ 新建项目</button></div>
            <div id="projectTable">${items.length ? `<div class="table-scroll"><table class="data-table">
              <thead><tr><th>项目名称</th><th>项目说明</th><th>状态</th><th>创建时间</th><th>操作</th></tr></thead>
              <tbody>${items.map(p => `<tr>
                <td>${esc(p.name)}</td><td><div class="cell-clamp">${valueHtml(p.description, 'description', true)}</div></td>
                <td><span class="status-pill ${statusClass(p.status)}">${friendlyStatus(p.status)}</span></td>
                <td>${esc(formatDate(p.created_at))}</td>
                <td><div class="report-links">
                  <button class="link-btn" data-view-p="${p.id}">查看</button>
                  <button class="link-btn" data-edit-p="${p.id}">修改</button>
                  <button class="link-btn danger" data-del-p="${p.id}">删除</button>
                </div></td></tr>`).join('')}</tbody></table></div>` : '<div class="empty-hint">还没有项目，点击右上角新建。</div>'}</div>
        </div>`;
        $('newProject').onclick = () => openFormModal('proj.create', { title:'新建项目', onDone: async () => {
            await loadProjects(); renderProjectList();
        }});
        $('contentBody').querySelectorAll('[data-view-p]').forEach(b => b.onclick = () => {
            const p = items.find(x => x.id === Number(b.getAttribute('data-view-p')));
            showDetail('项目详情', p);
        });
        $('contentBody').querySelectorAll('[data-edit-p]').forEach(b => b.onclick = () => {
            const p = items.find(x => x.id === Number(b.getAttribute('data-edit-p')));
            openFormModal('proj.update', { title:'修改项目', initial:p, onDone: async () => {
                await loadProjects(); renderProjectList();
            }});
        });
        $('contentBody').querySelectorAll('[data-del-p]').forEach(b => b.onclick = () => {
            const id = b.getAttribute('data-del-p');
            const p = items.find(x => x.id === Number(id));
            confirmAction('删除项目', `确认删除「${p.name}」吗？项目内存在未归档数据时无法删除。`, async () => {
                const r = await API.del(`/api/projects/${id}`);
                if (r.ok && r.body.code === 0) {
                    toast('项目已删除', 'success');
                    await loadProjects(); renderProjectList();
                } else toast((r.body && r.body.message) || '删除失败', 'error');
            });
        });
    }

    async function renderEnvList() {
        if (!requireProject()) return;
        const data = await fetchList(`/api/projects/${state.selectedProject}/envs`);
        if (!data) return;
        const items = Array.isArray(data) ? data : (data.items || []);
        $('contentBody').innerHTML = `<div class="card">
            <div class="view-head"><div><h3>测试环境</h3><p>环境用于指定测试地址、账号和变量。项目名称无需在这里填写。</p></div>
            <button class="btn btn-primary" id="newEnv">＋ 新建环境</button></div>
            <div id="envTable">${items.length ? `<div class="table-scroll"><table class="data-table">
              <thead><tr><th>环境名称</th><th>网页地址</th><th>接口地址</th><th>超时</th><th>操作</th></tr></thead>
              <tbody>${items.map(e => `<tr><td>${esc(e.env_name)}</td><td>${esc(e.web_base_url || '—')}</td>
                <td>${esc(e.api_base_url || '—')}</td><td>${esc(e.timeout)} 秒</td>
                <td><div class="report-links"><button class="link-btn" data-view-e="${e.id}">查看</button>
                <button class="link-btn" data-edit-e="${e.id}">修改</button>
                <button class="link-btn" data-check-e="${e.id}">检测连通</button></div></td></tr>`).join('')}
              </tbody></table></div>` : '<div class="empty-hint">当前项目还没有环境。</div>'}</div>
        </div>`;
        $('newEnv').onclick = () => openFormModal('proj.envCreate', { title:'新建环境', onDone:renderEnvList });
        $('contentBody').querySelectorAll('[data-view-e]').forEach(b => b.onclick = () => {
            showDetail('环境详情', items.find(x => x.id === Number(b.getAttribute('data-view-e'))));
        });
        $('contentBody').querySelectorAll('[data-edit-e]').forEach(b => b.onclick = () => {
            const env = items.find(x => x.id === Number(b.getAttribute('data-edit-e')));
            openFormModal('proj.envUpdate', { title:'修改环境', initial:env, onDone:renderEnvList });
        });
        $('contentBody').querySelectorAll('[data-check-e]').forEach(b => b.onclick = async () => {
            const r = await API.post(`/api/envs/${b.getAttribute('data-check-e')}/check?project_id=${state.selectedProject}`, {});
            showDetail('连通性检测结果', r.body && r.body.data);
            if (!r.ok || r.body.code !== 0) toast('检测未通过', 'error');
        });
    }

    async function renderCaseList() {
        if (!requireProject()) return;
        const data = await fetchList(`/api/projects/${state.selectedProject}/cases?page=1&page_size=200`);
        if (!data) return;
        const items = data.items || [];
        $('contentBody').innerHTML = `<div class="card">
            <div class="view-head"><div><h3>测试用例列表</h3><p>在 AI 指令工作台生成或手动新建的用例都会显示在这里。点「查看」可看到完整字段。</p></div>
            <div class="report-links"><button class="btn" id="newCase">＋ 新建用例</button>
            <button class="btn" id="exportCases">导出 Excel</button>
            <button class="btn btn-primary" id="goRun">一键执行（已评审）→</button></div></div>
            <div id="caseTableWrap">${items.length ? `<div class="table-scroll"><table class="data-table">
              <thead><tr><th>用例名称</th><th>类型</th><th>优先级</th><th>评审状态</th><th>预期结果</th><th>操作</th></tr></thead>
              <tbody>${items.map(c => `<tr>
                <td>${esc(c.case_name)}</td><td>${friendlyType(c.case_type)}</td><td>${esc(c.priority)}</td>
                <td><span class="status-pill ${statusClass(c.review_status)}">${friendlyStatus(c.review_status)}</span></td>
                <td><div class="cell-clamp">${esc(c.expected || '—')}</div></td>
                <td><div class="report-links"><button class="link-btn" data-view-c="${c.id}">查看</button>
                  <button class="link-btn" data-edit-c="${c.id}">修改</button>
                  <button class="link-btn" data-run-case="${c.id}">执行</button>
                  <button class="link-btn danger" data-del-c="${c.id}">删除</button></div></td></tr>`).join('')}
              </tbody></table></div>` : '<div class="empty-hint">当前项目还没有用例。请到「AI 指令工作台」上传需求生成，或点击右上角新建。</div>'}</div>
        </div>`;
        $('newCase').onclick = () => openApi('case.create');
        $('exportCases').onclick = async () => {
            try {
                await API.download(`/api/projects/${state.selectedProject}/cases/export`, '测试用例.xlsx');
                toast('用例已导出为 Excel', 'success');
            } catch (e) { toast(e.message, 'error'); }
        };
        $('goRun').onclick = () => openApi('run.create');
        $('contentBody').querySelectorAll('[data-view-c]').forEach(b => b.onclick = async () => {
            const id = Number(b.getAttribute('data-view-c'));
            const c = items.find(x => x.id === id);
            const versions = await fetchList(`/api/cases/${id}/versions?project_id=${state.selectedProject}`);
            const latest = versions && versions.length ? versions[versions.length - 1] : null;
            const merged = Object.assign({}, latest && latest.snapshot ? latest.snapshot : {}, c);
            showDetail(`用例详情：${c.case_name}`, merged);
        });
        $('contentBody').querySelectorAll('[data-edit-c]').forEach(b => b.onclick = () => {
            const id = Number(b.getAttribute('data-edit-c'));
            openFormModal('case.update', { title:'修改用例', initial:{ case_id:id }, onDone:renderCaseList });
        });
        $('contentBody').querySelectorAll('[data-run-case]').forEach(b => b.onclick = () => {
            state.preselectCases = [Number(b.getAttribute('data-run-case'))];
            openApi('run.create');
        });
        $('contentBody').querySelectorAll('[data-del-c]').forEach(b => b.onclick = () => {
            const id = Number(b.getAttribute('data-del-c'));
            const c = items.find(x => x.id === id);
            confirmAction('删除测试用例', `确认删除用例「${c ? c.case_name : id}」吗？它的历史版本也会一起删除，删除后无法恢复。`, async () => {
                try {
                    const r = await API.del(`/api/cases/${id}?project_id=${state.selectedProject}`);
                    if (r.ok && r.body.code === 0) { toast('用例已删除', 'success'); renderCaseList(); }
                    else toast((r.body && r.body.message) || '删除失败', 'error');
                } catch (e) { toast(e.message, 'error'); }
            });
        });
    }

    async function renderCaseDelete() {
        if (!requireProject()) return;
        const data = await fetchList(`/api/projects/${state.selectedProject}/cases?page=1&page_size=200`);
        if (!data) return;
        const items = data.items || [];
        $('contentBody').innerHTML = `<div class="card">
            <div class="view-head"><div><h3>删除测试用例</h3><p>下面用表格列出当前项目的全部测试用例。勾选要删除的（可以全选），点「删除选中」即可，不用手填用例编号。已执行过、生成过报告的用例不能删除。</p></div>
            <button class="btn" id="reloadDelCases">刷新列表</button></div>
            <div id="delCaseWrap">${items.length ? `<div class="table-scroll"><table class="data-table">
              <thead><tr><th style="width:48px">勾选</th><th>用例名称</th><th>类型</th><th>优先级</th><th>评审状态</th><th>预期结果</th><th>操作</th></tr></thead>
              <tbody>${items.map(c => `<tr>
                <td><input type="checkbox" class="del-case-check" value="${c.id}"></td>
                <td>${esc(c.case_name)}</td><td>${friendlyType(c.case_type)}</td><td>${esc(c.priority)}</td>
                <td><span class="status-pill ${statusClass(c.review_status)}">${friendlyStatus(c.review_status)}</span></td>
                <td><div class="cell-clamp">${esc(c.expected || '—')}</div></td>
                <td><button class="link-btn danger" data-del-one="${c.id}">删除</button></td></tr>`).join('')}
              </tbody></table></div>` : '<div class="empty-hint">当前项目还没有用例，无需删除。</div>'}</div>
            ${items.length ? `<div class="panel-actions">
                <button class="btn btn-danger" id="delSelectedCases">🗑 删除选中的用例</button>
                <button class="btn" id="delSelAll">全选</button>
                <button class="btn" id="delSelNone">全不选</button>
            </div>` : ''}
        </div>`;
        $('reloadDelCases').onclick = renderCaseDelete;

        const deleteCases = async (ids) => {
            let okCnt = 0, failCnt = 0, failMsg = '';
            for (const id of ids) {
                try {
                    const r = await API.del(`/api/cases/${id}?project_id=${state.selectedProject}`);
                    if (r.ok && r.body.code === 0) okCnt++;
                    else { failCnt++; failMsg = (r.body && r.body.message) || '删除失败'; }
                } catch (e) { failCnt++; failMsg = e.message; }
            }
            if (failCnt) toast(`成功删除 ${okCnt} 条，${failCnt} 条未删除：${failMsg}`, 'error');
            else toast(`已删除 ${okCnt} 条用例`, 'success');
            renderCaseDelete();
        };

        const delOneBtns = $('contentBody').querySelectorAll('[data-del-one]');
        delOneBtns.forEach(b => b.onclick = () => {
            const id = Number(b.getAttribute('data-del-one'));
            const c = items.find(x => x.id === id);
            confirmAction('删除测试用例', `确认删除用例「${c ? c.case_name : id}」吗？它的历史版本也会一起删除，删除后无法恢复。`, () => deleteCases([id]));
        });

        const selAll = $('delSelAll'), selNone = $('delSelNone'), delSel = $('delSelectedCases');
        if (selAll) selAll.onclick = () => document.querySelectorAll('.del-case-check').forEach(i => { i.checked = true; });
        if (selNone) selNone.onclick = () => document.querySelectorAll('.del-case-check').forEach(i => { i.checked = false; });
        if (delSel) delSel.onclick = () => {
            const ids = Array.from(document.querySelectorAll('.del-case-check:checked')).map(i => Number(i.value));
            if (!ids.length) { toast('请先勾选要删除的用例', 'error'); return; }
            confirmAction('批量删除测试用例', `确认删除勾选的 ${ids.length} 条用例吗？它们的历史版本也会一起删除，删除后无法恢复。`, () => deleteCases(ids));
        };
    }

    async function renderRunCreate() {
        if (!requireProject()) return;
        $('contentBody').innerHTML = `<div class="card">
            <div class="view-head"><div><h3>发起执行</h3><p>勾选要执行的用例，点“开始执行”即可，系统会自动生成报告。只有评审通过的用例才能执行。</p></div>
            <button class="btn" id="reloadCases">刷新用例</button></div>
            <div id="runCaseWrap"><div class="empty-hint">正在加载用例…</div></div>
            <div class="panel-actions">
                <button class="btn btn-primary" id="startRun">▶ 开始执行</button>
                <button class="btn" id="quickRun">⚡ 一键执行全部已评审用例</button>
                <button class="btn" id="selectAll">全选</button><button class="btn" id="selectNone">全不选</button>
            </div><div id="runProgress"></div>
        </div>`;
        $('reloadCases').onclick = renderRunCreate;
        await loadRunCases();
        $('quickRun').onclick = () => {
            document.querySelectorAll('.run-case-check').forEach(i => { i.checked = !!i.getAttribute('data-approved'); });
            startRun();
        };
        $('selectAll').onclick = () => document.querySelectorAll('.run-case-check').forEach(i => { i.checked = true; });
        $('selectNone').onclick = () => document.querySelectorAll('.run-case-check').forEach(i => { i.checked = false; });
        $('startRun').onclick = startRun;
    }

    async function loadRunCases() {
        const wrap = $('runCaseWrap');
        if (!wrap) return;
        const data = await fetchList(`/api/projects/${state.selectedProject}/cases?page=1&page_size=200`);
        if (!data) return;
        const items = data.items || [];
        if (!items.length) { wrap.innerHTML = '<div class="empty-hint">暂无用例。请先到 AI 指令工作台生成测试用例。</div>'; return; }
        const preselect = state.preselectCases || [];
        wrap.innerHTML = `<div class="run-case-list">${items.map(c => {
            const approved = c.review_status === 'approved';
            return `<label class="run-case">
            <input type="checkbox" class="run-case-check" value="${c.id}" ${approved ? 'data-approved="1"' : ''} ${preselect.includes(c.id) ? 'checked' : ''}>
            <span><span class="case-name">${esc(c.case_name)}</span>
            <span class="case-meta"> · ${friendlyType(c.case_type)} · ${esc(c.priority || 'P2')} · ${friendlyStatus(c.review_status)}<br>
            ${esc(c.expected || '未填写预期结果')}${approved ? '' : '<br><span style="color:var(--danger)">未评审通过，不可执行</span>'}</span></span></label>`;
        }).join('')}</div>`;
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
            for (let i = 0; i < 90; i++) {
                await new Promise(res => setTimeout(res, 1000));
                const t = await API.getTask(state.selectedProject, task_id);
                if (!t.ok || !t.body || t.body.code !== 0) continue;
                if (['success','failed','error'].includes(t.body.data.status)) break;
            }
            const run = await fetchList(`/api/runs/${run_id}?project_id=${state.selectedProject}`);
            let items = [];
            for (let i = 0; i < 15; i++) {
                const reports = await fetchList(`/api/reports?project_id=${state.selectedProject}`);
                items = Array.isArray(reports) ? reports : ((reports && reports.items) || []);
                if (items.length && !['pending','generating','queued'].includes(items[0].status)) break;
                await new Promise(res => setTimeout(res, 1000));
            }
            const latest = items[0];
            const reportHtml = latest ? `<div class="view-head" style="margin-top:14px">
                <div><h3>自动生成的报告</h3><p>${esc(latest.name)} · ${friendlyStatus(latest.status)}</p></div>
                <div class="report-links">
                  <button class="link-btn" data-dl="docx" data-id="${latest.id}">下载 Word</button>
                  <button class="link-btn" data-dl="md" data-id="${latest.id}">下载 Markdown</button>
                  <button class="link-btn" data-dl="html" data-id="${latest.id}">下载网页版</button>
                </div></div>` : '<div class="view-head" style="margin-top:14px"><p>报告正在生成中，可稍后在「测试报告」中查看。</p></div>';
            const hint = run && run.error > 0
                ? '<p style="font-size:12px;color:var(--text-3);margin-top:12px;line-height:1.7">提示：界面用例需要 agent-browser 浏览器服务配合执行，未启动时结果会如实记为"待人工复核"，不会误判为通过。接口用例不受影响。详情可查看报告。</p>' : '';
            progress.innerHTML = `<div class="view-head" style="margin-top:16px"><h3>执行完成</h3>
                <span class="status-pill ${statusClass(run && run.status)}">${friendlyStatus(run && run.status)}</span></div>
                <div class="run-stats">
                  <div><b>${run ? run.total : '—'}</b>用例总数</div><div><b>${run ? run.passed : '—'}</b>通过</div>
                  <div><b>${run ? run.failed : '—'}</b>失败</div><div><b>${run ? run.blocked : '—'}</b>阻塞</div>
                  <div><b>${run ? run.error : '—'}</b>错误</div></div>${hint}${reportHtml}`;
            progress.querySelectorAll('[data-dl]').forEach(b => b.onclick = async () => {
                try {
                    await API.download(`/api/reports/${b.getAttribute('data-id')}/download?project_id=${state.selectedProject}&format=${b.getAttribute('data-dl')}`,
                        `测试报告.${b.getAttribute('data-dl')}`);
                } catch (e) { toast(e.message, 'error'); }
            });
        } catch (e) {
            progress.innerHTML = `<div class="run-stats">出错：${esc(e.message)}</div>`;
        } finally {
            btn.disabled = false; btn.textContent = '▶ 开始执行';
        }
    }

    async function renderRunList() {
        if (!requireProject()) return;
        const data = await fetchList(`/api/runs?project_id=${state.selectedProject}&page=1&page_size=100`);
        if (!data) return;
        const items = data.items || [];
        $('contentBody').innerHTML = `<div class="card">
            <div class="view-head"><div><h3>执行记录</h3><p>查看每次执行的统计结果，点「查看结果」可看到每条用例的状态。</p></div>
            <button class="btn btn-primary" id="goRun2">发起执行 →</button></div>
            <div id="runTableWrap">${items.length ? `<div class="table-scroll"><table class="data-table">
              <thead><tr><th>批次</th><th>状态</th><th>用例数</th><th>通过</th><th>失败</th><th>阻塞</th><th>错误</th><th>时间</th><th>操作</th></tr></thead>
              <tbody>${items.map(r => `<tr><td>#${r.id}</td>
                <td><span class="status-pill ${statusClass(r.status)}">${friendlyStatus(r.status)}</span></td>
                <td>${r.total}</td><td>${r.passed}</td><td>${r.failed}</td><td>${r.blocked}</td><td>${r.error}</td>
                <td>${esc(formatDate(r.created_at))}</td><td><div class="report-links">
                <button class="link-btn" data-detail="${r.id}">查看</button>
                <button class="link-btn" data-result="${r.id}">用例结果</button>
                <button class="link-btn" data-retry="${r.id}">重试失败</button></div></td></tr>`).join('')}
              </tbody></table></div>` : '<div class="empty-hint">还没有执行记录。先到「发起执行」勾选用例开始一次测试吧。</div>'}</div>
        </div>`;
        $('goRun2').onclick = () => openApi('run.create');
        $('contentBody').querySelectorAll('[data-detail]').forEach(b => b.onclick = async () => {
            const d = await fetchList(`/api/runs/${b.getAttribute('data-detail')}?project_id=${state.selectedProject}`);
            showDetail('执行详情', d);
        });
        $('contentBody').querySelectorAll('[data-retry]').forEach(b => b.onclick = async () => {
            const r = await API.post(`/api/runs/${b.getAttribute('data-retry')}/retry?project_id=${state.selectedProject}`, {});
            toast(r.ok && r.body.code === 0 ? '已重新发起执行' : '重试失败', r.ok && r.body.code === 0 ? 'success' : 'error');
        });
        $('contentBody').querySelectorAll('[data-result]').forEach(b => b.onclick = async () => {
            const runId = b.getAttribute('data-result');
            const res = await fetchList(`/api/runs/${runId}/results?project_id=${state.selectedProject}`);
            if (!res) return;
            const rows = [
                ...(res.ui || []).map(x => ({ ...x, result_type:'ui', 结果类型:'界面用例' })),
                ...(res.api || []).map(x => ({ ...x, result_type:'api', 结果类型:'接口用例' }))
            ];
            const html = `<div id="resultTable">${rows.length ? `<div class="table-scroll"><table class="data-table">
                <thead><tr><th>结果编号</th><th>用例编号</th><th>类型</th><th>状态</th><th>说明</th><th>操作</th></tr></thead><tbody>
                ${rows.map(x => `<tr><td>#${x.id}</td><td>#${x.case_id}</td><td>${friendlyType(x.result_type)}</td>
                  <td><span class="status-pill ${statusClass(x.status)}">${friendlyStatus(x.status)}</span></td>
                  <td>${esc(x.llm_comment || x.error_msg || (x.response_status != null ? 'HTTP ' + x.response_status : '—'))}</td>
                  <td><button class="link-btn" data-defect="${x.id}|${x.result_type}">登记缺陷</button></td></tr>`).join('')}
                </tbody></table></div>` : '<div class="empty-hint">该批次暂无用例结果</div>'}</div>`;
            showModal(`批次 #${runId} 的用例结果`, html, true);
            $('resultTable').querySelectorAll('[data-defect]').forEach(btn => btn.onclick = () => {
                const [id, type] = btn.getAttribute('data-defect').split('|');
                hideModal();
                openFormModal('defect.create', { title:'登记缺陷', initial:{ case_result_id:Number(id), result_type:type } });
            });
        });
    }

    async function renderDefectList() {
        if (!requireProject()) return;
        const data = await fetchList(`/api/defects?project_id=${state.selectedProject}`);
        if (!data) return;
        const items = Array.isArray(data) ? data : (data.items || []);
        $('contentBody').innerHTML = `<div class="card">
            <div class="view-head"><div><h3>缺陷列表</h3><p>可以在执行结果里登记缺陷，也可以在这里修改状态。</p></div>
            <button class="btn btn-primary" id="newDefect">＋ 登记缺陷</button></div>
            <div>${items.length ? `<div class="table-scroll"><table class="data-table">
              <thead><tr><th>缺陷标题</th><th>状态</th><th>负责人</th><th>登记时间</th><th>操作</th></tr></thead>
              <tbody>${items.map(d => `<tr><td>${esc(d.title)}</td>
                <td><span class="status-pill ${statusClass(d.status)}">${friendlyStatus(d.status)}</span></td>
                <td>${esc(d.assignee || '—')}</td><td>${esc(formatDate(d.created_at))}</td>
                <td><div class="report-links"><button class="link-btn" data-view-d="${d.id}">查看</button>
                <button class="link-btn" data-edit-d="${d.id}">修改</button>
                <button class="link-btn" data-retest-d="${d.id}">复测</button></div></td></tr>`).join('')}
              </tbody></table></div>` : '<div class="empty-hint">暂无缺陷记录。</div>'}</div>
        </div>`;
        $('newDefect').onclick = () => openFormModal('defect.create', { title:'登记缺陷', onDone:renderDefectList });
        $('contentBody').querySelectorAll('[data-view-d]').forEach(b => b.onclick = () => {
            showDetail('缺陷详情', items.find(x => x.id === Number(b.getAttribute('data-view-d'))));
        });
        $('contentBody').querySelectorAll('[data-edit-d]').forEach(b => b.onclick = () => {
            openFormModal('defect.update', { title:'修改缺陷',
                initial:{ defect_id:Number(b.getAttribute('data-edit-d')) }, onDone:renderDefectList });
        });
        $('contentBody').querySelectorAll('[data-retest-d]').forEach(b => b.onclick = async () => {
            const r = await API.post(`/api/defects/${b.getAttribute('data-retest-d')}/retest?project_id=${state.selectedProject}`, {});
            toast(r.ok && r.body.code === 0 ? '复测已发起' : '复测发起失败', r.ok && r.body.code === 0 ? 'success' : 'error');
        });
    }

    async function renderReportList() {
        if (!requireProject()) return;
        const data = await fetchList(`/api/reports?project_id=${state.selectedProject}`);
        if (!data) return;
        const items = Array.isArray(data) ? data : (data.items || []);
        $('contentBody').innerHTML = `<div class="card">
            <div class="view-head"><div><h3>测试报告</h3><p>每次执行完成后，系统会自动在这里生成一份报告，可下载 Word / Markdown / 网页版。</p></div>
            <div class="report-links"><button class="btn" id="refreshReports">刷新列表</button>
            <button class="btn btn-primary" id="newReport">＋ 生成报告</button></div></div>
            <div>${items.length ? `<div class="table-scroll"><table class="data-table">
              <thead><tr><th>报告名称</th><th>状态</th><th>生成时间</th><th>操作</th></tr></thead>
              <tbody>${items.map(r => `<tr><td>${esc(r.name)}</td>
                <td><span class="status-pill ${statusClass(r.status)}">${friendlyStatus(r.status)}</span></td>
                <td>${esc(formatDate(r.created_at))}</td><td><div class="report-links">
                <button class="link-btn" data-view-r="${r.id}">查看内容</button>
                <button class="link-btn" data-report="${r.id}" data-fmt="docx">Word</button>
                <button class="link-btn" data-report="${r.id}" data-fmt="md">Markdown</button>
                <button class="link-btn" data-report="${r.id}" data-fmt="html">网页版</button></div></td></tr>`).join('')}
              </tbody></table></div>` : '<div class="empty-hint">暂无报告。发起一次执行后会自动生成。</div>'}</div>
        </div>`;
        $('refreshReports').onclick = renderReportList;
        $('newReport').onclick = () => openApi('report.create');
        $('contentBody').querySelectorAll('[data-view-r]').forEach(b => b.onclick = async () => {
            const r = await fetchList(`/api/reports/${b.getAttribute('data-view-r')}?project_id=${state.selectedProject}`);
            showDetail('报告内容', r);
        });
        $('contentBody').querySelectorAll('[data-report]').forEach(b => b.onclick = async () => {
            try {
                await API.download(`/api/reports/${b.getAttribute('data-report')}/download?project_id=${state.selectedProject}&format=${b.getAttribute('data-fmt')}`,
                    `测试报告.${b.getAttribute('data-fmt')}`);
            } catch (e) { toast(e.message, 'error'); }
        });
    }

    // ---------- 初始化 ----------
    async function init() {
        $('loginForm').addEventListener('submit', doLogin);
        $('btnLogout').onclick = () => { API.setToken(''); showLogin(); toast('已退出登录'); };
        $('genericClose').onclick = hideModal;
        $('genericMask').onclick = (e) => { if (e.target === $('genericMask')) hideModal(); };
        $('projectSelect').onchange = (e) => {
            state.selectedProject = e.target.value;
            localStorage.setItem('atp_project', state.selectedProject);
            if (state.currentApi) openApi(state.currentApi);
        };
        $('mobileMenu').onclick = () => $('sidebar').classList.toggle('show');
        renderNav();
        if (API.token) { hideLogin(); await loadProjects(); }
        else showLogin();
        renderWorkbench();
        setHeader('AI 指令工作台', REGISTRY.workbench.desc);
    }

    window.ATP = { showLogin, toast, showDetail };
    document.addEventListener('DOMContentLoaded', init);
})();
