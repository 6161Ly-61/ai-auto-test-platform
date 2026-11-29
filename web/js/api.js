/* API 请求封装：统一处理认证、响应与错误 */
const API = {
    base: '',
    token: localStorage.getItem('atp_token') || '',

    setToken(token) {
        this.token = token;
        if (token) localStorage.setItem('atp_token', token);
        else localStorage.removeItem('atp_token');
    },

    headers(json = true) {
        const h = {};
        if (this.token) h['Authorization'] = 'Bearer ' + this.token;
        if (json) h['Content-Type'] = 'application/json';
        return h;
    },

    async parse(res) {
        const text = await res.text();
        let data;
        try { data = text ? JSON.parse(text) : {}; }
        catch (e) { data = { code: -1, message: '响应不是有效 JSON', data: { raw: text } }; }
        if (res.status === 401) {
            this.setToken('');
            if (window.ATP && window.ATP.showLogin) window.ATP.showLogin();
            throw new Error('登录已失效，请重新登录');
        }
        return { status: res.status, ok: res.ok, body: data };
    },

    async request(method, path, opts = {}) {
        const url = this.base + path;
        const init = { method, headers: this.headers(opts.json !== false) };
        if (opts.body !== undefined) init.body = JSON.stringify(opts.body);
        if (opts.formData) {
            init.body = opts.formData;
            delete init.headers['Content-Type'];
        }
        try {
            const res = await fetch(url, init);
            return await this.parse(res);
        } catch (e) {
            return { status: 0, ok: false, body: { code: -1, message: '网络错误：' + e.message, data: null } };
        }
    },

    get(path) { return this.request('GET', path); },
    post(path, body) { return this.request('POST', path, { body }); },
    put(path, body) { return this.request('PUT', path, { body }); },
    del(path) { return this.request('DELETE', path); },

    async login(username, password) {
        const r = await this.request('POST', '/api/auth/login', { body: { username, password } });
        if (r.ok && r.body && r.body.data && r.body.data.access_token) {
            this.setToken(r.body.data.access_token);
        }
        return r;
    },

    uploadRequirement(projectId, text, files) {
        const fd = new FormData();
        (files || []).forEach(f => fd.append('files', f));
        // 后端将文字内容作为查询参数接收，放在表单里会被忽略
        const qs = text ? '?text_content=' + encodeURIComponent(text) : '';
        return this.request('POST', `/api/projects/${projectId}/requirements${qs}`, { formData: fd, json: false });
    },

    getTask(projectId, taskId) {
        return this.get(`/api/generation-tasks/${taskId}?project_id=${projectId}`);
    },

    async download(path, filename) {
        const res = await fetch(this.base + path, { headers: this.headers(false) });
        if (res.status === 401) {
            this.setToken('');
            if (window.ATP && window.ATP.showLogin) window.ATP.showLogin();
            throw new Error('登录已失效，请重新登录');
        }
        if (!res.ok) throw new Error('下载失败（HTTP ' + res.status + '）');
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename || 'download';
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
    }
};

window.API = API;
