/* 功能注册表：左侧导航分组 + 接口定义（自动生成调用面板） */

const REGISTRY = {
    workbench: {
        key: 'workbench', name: 'AI 指令工作台', icon: '✦', special: 'workbench',
        desc: '用自然语言下达测试任务，或上传需求文档让 AI 自动生成测试用例'
    },
    groups: [
        {
            key: 'auth', name: '认证与用户', icon: '◉',
            apis: [
                { key: 'auth.login', method: 'POST', path: '/api/auth/login', name: '用户登录',
                  desc: '输入账号密码登录，获取访问令牌',
                  params: [ {n:'username',in:'body',label:'用户名',default:'admin',req:true}, {n:'password',in:'body',label:'密码',type:'password',default:'admin123',req:true} ] },
                { key: 'auth.me', method: 'GET', path: '/api/auth/me', name: '查看当前用户', desc: '查看当前登录账号信息', params: [] },
                { key: 'auth.users', method: 'GET', path: '/api/users', name: '查看用户列表', desc: '列出所有用户（管理员）', params: [] },
                { key: 'auth.userCreate', method: 'POST', path: '/api/users', name: '新建用户',
                  desc: '创建新用户账号（管理员）',
                  params: [ {n:'username',in:'body',label:'用户名',req:true}, {n:'password',in:'body',label:'密码',type:'password',req:true}, {n:'display_name',in:'body',label:'显示名称'}, {n:'role',in:'body',label:'角色',type:'select',options:['admin','test_lead','test_engineer'],default:'test_engineer'} ] }
            ]
        },
        {
            key: 'projects', name: '项目与环境', icon: '◫',
            apis: [
                { key: 'proj.list', method: 'GET', path: '/api/projects', name: '查看项目列表', desc: '分页查询所有项目',
                  params: [ {n:'page',in:'query',label:'页码',type:'number',default:'1'}, {n:'page_size',in:'query',label:'每页条数',type:'number',default:'20'} ] },
                { key: 'proj.create', method: 'POST', path: '/api/projects', name: '新建项目', desc: '创建一个新的测试项目',
                  params: [ {n:'name',in:'body',label:'项目名称',req:true}, {n:'description',in:'body',label:'项目描述',type:'textarea'} ] },
                { key: 'proj.update', method: 'PUT', path: '/api/projects/{project_id}', name: '修改项目', desc: '修改项目基本信息',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true}, {n:'name',in:'body',label:'项目名称'}, {n:'description',in:'body',label:'项目描述',type:'textarea'}, {n:'status',in:'body',label:'状态',type:'select',options:['enabled','disabled']} ] },
                { key: 'proj.delete', method: 'DELETE', path: '/api/projects/{project_id}', name: '删除项目', desc: '删除项目（需先归档数据）',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true} ] },
                { key: 'proj.envs', method: 'GET', path: '/api/projects/{project_id}/envs', name: '查看环境列表', desc: '列出项目下的测试环境',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true} ] },
                { key: 'proj.envCreate', method: 'POST', path: '/api/projects/{project_id}/envs', name: '新建环境', desc: '新增一个测试环境',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true}, {n:'name',in:'body',label:'环境名称',req:true}, {n:'base_url',in:'body',label:'基础地址'}, {n:'variables',in:'body',label:'变量(JSON)',type:'textarea',default:'{}'} ] },
                { key: 'proj.envUpdate', method: 'PUT', path: '/api/envs/{env_id}', name: '修改环境', desc: '修改测试环境配置',
                  params: [ {n:'env_id',in:'path',label:'环境ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'name',in:'body',label:'环境名称'}, {n:'base_url',in:'body',label:'基础地址'} ] },
                { key: 'proj.envCheck', method: 'POST', path: '/api/envs/{env_id}/check', name: '检测环境连通性', desc: '检查环境是否可访问',
                  params: [ {n:'env_id',in:'path',label:'环境ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true} ] }
            ]
        },
        {
            key: 'requirements', name: '需求与场景', icon: '◈',
            apis: [
                { key: 'req.get', method: 'GET', path: '/api/requirements/{requirement_id}', name: '查看需求详情', desc: '查看需求的解析结果',
                  params: [ {n:'requirement_id',in:'path',label:'需求ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true} ] },
                { key: 'req.gen', method: 'POST', path: '/api/requirements/{requirement_id}/generate-cases', name: '按需求生成用例', desc: '根据需求异步生成用例',
                  params: [ {n:'requirement_id',in:'path',label:'需求ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true} ] },
                { key: 'req.task', method: 'GET', path: '/api/generation-tasks/{task_id}', name: '查询生成任务', desc: '查询 AI 生成任务进度与结果',
                  params: [ {n:'task_id',in:'path',label:'任务ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true} ] },
                { key: 'req.sceneCreate', method: 'POST', path: '/api/projects/{project_id}/scenes', name: '新建页面场景', desc: '登记一个待识别的页面',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true}, {n:'url',in:'body',label:'页面地址',req:true}, {n:'scene_name',in:'body',label:'场景名称'}, {n:'env_id',in:'body',label:'环境ID',type:'number'} ] },
                { key: 'req.scenes', method: 'GET', path: '/api/projects/{project_id}/scenes', name: '查看场景列表', desc: '列出项目下所有页面场景',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true} ] },
                { key: 'req.reanalyze', method: 'POST', path: '/api/scenes/{scene_id}/re-analyze', name: '重新识别场景', desc: '重新分析页面场景',
                  params: [ {n:'scene_id',in:'path',label:'场景ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true} ] }
            ]
        },
        {
            key: 'apis', name: '接口管理', icon: '⌘',
            apis: [
                { key: 'api.collections', method: 'GET', path: '/api/projects/{project_id}/collections', name: '查看接口集合', desc: '列出项目的接口分组',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true} ] },
                { key: 'api.colCreate', method: 'POST', path: '/api/projects/{project_id}/collections', name: '新建接口集合', desc: '创建接口分组',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true}, {n:'name',in:'body',label:'集合名称',req:true}, {n:'description',in:'body',label:'描述',type:'textarea'} ] },
                { key: 'api.colUpdate', method: 'PUT', path: '/api/collections/{collection_id}', name: '修改接口集合', desc: '修改接口分组',
                  params: [ {n:'collection_id',in:'path',label:'集合ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'name',in:'body',label:'集合名称'}, {n:'description',in:'body',label:'描述',type:'textarea'} ] },
                { key: 'api.colDelete', method: 'DELETE', path: '/api/collections/{collection_id}', name: '删除接口集合', desc: '删除接口分组',
                  params: [ {n:'collection_id',in:'path',label:'集合ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true} ] },
                { key: 'api.list', method: 'GET', path: '/api/collections/{collection_id}/apis', name: '查看接口列表', desc: '列出集合内的接口',
                  params: [ {n:'collection_id',in:'path',label:'集合ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true} ] },
                { key: 'api.create', method: 'POST', path: '/api/collections/{collection_id}/apis', name: '新建接口', desc: '手动新增接口定义',
                  params: [ {n:'collection_id',in:'path',label:'集合ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'name',in:'body',label:'接口名称',req:true}, {n:'method',in:'body',label:'请求方法',type:'select',options:['GET','POST','PUT','DELETE','PATCH'],default:'GET'}, {n:'path',in:'body',label:'接口路径',req:true} ] },
                { key: 'api.update', method: 'PUT', path: '/api/apis/{api_id}', name: '修改接口', desc: '修改接口定义',
                  params: [ {n:'api_id',in:'path',label:'接口ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'name',in:'body',label:'接口名称'}, {n:'method',in:'body',label:'请求方法',type:'select',options:['GET','POST','PUT','DELETE','PATCH']}, {n:'path',in:'body',label:'接口路径'} ] },
                { key: 'api.delete', method: 'DELETE', path: '/api/apis/{api_id}', name: '删除接口', desc: '删除接口定义',
                  params: [ {n:'api_id',in:'path',label:'接口ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true} ] },
                { key: 'api.import', method: 'POST', path: '/api/projects/{project_id}/apis/import', name: '导入 OpenAPI 文档', desc: '粘贴 OpenAPI/Swagger 内容批量导入',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true}, {n:'source',in:'body',label:'来源',type:'select',options:['paste','openapi_url'],default:'paste'}, {n:'content',in:'body',label:'文档内容',type:'textarea',req:true} ] },
                { key: 'api.debug', method: 'POST', path: '/api/apis/debug', name: '调试接口', desc: '发送一次请求查看响应',
                  params: [ {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'_raw',in:'body',label:'请求配置(JSON)',type:'textarea',bodyRaw:true,default:'{\n  "method": "GET",\n  "url": "https://example.com/api"\n}'} ] }
            ]
        },
        {
            key: 'cases', name: '测试用例', icon: '☑',
            apis: [
                { key: 'case.list', method: 'GET', path: '/api/projects/{project_id}/cases', name: '查看用例列表', desc: '查看当前项目的全部测试用例，可直接勾选执行',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true}, {n:'case_type',in:'query',label:'类型',type:'select',options:['','ui','api']}, {n:'review_status',in:'query',label:'评审状态'}, {n:'page',in:'query',label:'页码',type:'number',default:'1'}, {n:'page_size',in:'query',label:'每页条数',type:'number',default:'20'} ] },
                { key: 'case.create', method: 'POST', path: '/api/projects/{project_id}/cases', name: '新建用例', desc: '手动创建测试用例',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true}, {n:'case_name',in:'body',label:'用例名称',req:true}, {n:'case_type',in:'body',label:'类型',type:'select',options:['ui','api'],default:'ui'}, {n:'expected',in:'body',label:'预期结果',type:'textarea'}, {n:'priority',in:'body',label:'优先级',type:'select',options:['P0','P1','P2'],default:'P2'} ] },
                { key: 'case.gen', method: 'POST', path: '/api/projects/{project_id}/cases/generate', name: 'AI 生成用例', desc: '基于需求异步生成用例',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true}, {n:'_raw',in:'body',label:'生成参数(JSON)',type:'textarea',bodyRaw:true,default:'{}'} ] },
                { key: 'case.update', method: 'PUT', path: '/api/cases/{case_id}', name: '修改用例', desc: '修改用例（自动存版本）',
                  params: [ {n:'case_id',in:'path',label:'用例ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'case_name',in:'body',label:'用例名称'}, {n:'expected',in:'body',label:'预期结果',type:'textarea'} ] },
                { key: 'case.versions', method: 'GET', path: '/api/cases/{case_id}/versions', name: '查看用例版本', desc: '查看历史版本',
                  params: [ {n:'case_id',in:'path',label:'用例ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true} ] },
                { key: 'case.rollback', method: 'POST', path: '/api/cases/{case_id}/rollback', name: '回滚用例版本', desc: '恢复到指定版本',
                  params: [ {n:'case_id',in:'path',label:'用例ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'version',in:'query',label:'目标版本号',type:'number',req:true} ] },
                { key: 'case.review', method: 'POST', path: '/api/cases/{case_id}/review', name: '评审用例', desc: '通过或驳回用例',
                  params: [ {n:'case_id',in:'path',label:'用例ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'decision',in:'body',label:'评审结论',type:'select',options:['approved','rejected'],default:'approved'}, {n:'comment',in:'body',label:'评审意见',type:'textarea'} ] }
            ]
        },
        {
            key: 'suites', name: '测试套件', icon: '▤',
            apis: [
                { key: 'suite.list', method: 'GET', path: '/api/projects/{project_id}/suites', name: '查看套件列表', desc: '列出所有测试套件',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true} ] },
                { key: 'suite.create', method: 'POST', path: '/api/projects/{project_id}/suites', name: '新建套件', desc: '创建测试套件',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true}, {n:'name',in:'body',label:'套件名称',req:true}, {n:'suite_type',in:'body',label:'套件类型',type:'select',options:['smoke','regression','api_only','mixed'],default:'smoke'} ] },
                { key: 'suite.update', method: 'PUT', path: '/api/suites/{suite_id}', name: '修改套件', desc: '修改套件信息',
                  params: [ {n:'suite_id',in:'path',label:'套件ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'name',in:'body',label:'套件名称'}, {n:'suite_type',in:'body',label:'套件类型',type:'select',options:['smoke','regression','api_only','mixed']} ] },
                { key: 'suite.items', method: 'PUT', path: '/api/suites/{suite_id}/items', name: '配置套件用例', desc: '设置套件包含的用例',
                  params: [ {n:'suite_id',in:'path',label:'套件ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'_raw',in:'body',label:'用例列表(JSON)',type:'textarea',bodyRaw:true,default:'[\n  {"case_id": 1, "sort_order": 1}\n]'} ] }
            ]
        },
        {
            key: 'runs', name: '执行与证据', icon: '▶',
            apis: [
                { key: 'run.create', method: 'POST', path: '/api/runs', name: '发起执行', desc: '勾选测试用例后直接执行，完成后自动生成报告',
                  params: [ {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'_raw',in:'body',label:'执行配置(JSON)',type:'textarea',bodyRaw:true,default:'{\n  "env_id": 1,\n  "case_ids": [1],\n  "suite_type": "smoke",\n  "items": []\n}'} ] },
                { key: 'run.list', method: 'GET', path: '/api/runs', name: '查看执行记录', desc: '分页查看历史执行批次',
                  params: [ {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'page',in:'query',label:'页码',type:'number',default:'1'}, {n:'page_size',in:'query',label:'每页条数',type:'number',default:'20'} ] },
                { key: 'run.get', method: 'GET', path: '/api/runs/{run_id}', name: '查看执行详情', desc: '查看批次状态与统计',
                  params: [ {n:'run_id',in:'path',label:'批次ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true} ] },
                { key: 'run.retry', method: 'POST', path: '/api/runs/{run_id}/retry', name: '重试失败用例', desc: '重新执行失败用例',
                  params: [ {n:'run_id',in:'path',label:'批次ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true} ] },
                { key: 'run.results', method: 'GET', path: '/api/runs/{run_id}/results', name: '查看批次结果', desc: '列出所有用例结果',
                  params: [ {n:'run_id',in:'path',label:'批次ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true} ] },
                { key: 'run.uiResult', method: 'GET', path: '/api/ui-results/{result_id}', name: '查看 UI 结果', desc: '查看单条 UI 结果详情',
                  params: [ {n:'result_id',in:'path',label:'结果ID',type:'number',req:true} ] },
                { key: 'run.shots', method: 'GET', path: '/api/ui-results/{result_id}/screenshots', name: '查看步骤截图', desc: '列出截图记录',
                  params: [ {n:'result_id',in:'path',label:'结果ID',type:'number',req:true} ] },
                { key: 'run.apiResult', method: 'GET', path: '/api/api-results/{result_id}', name: '查看接口结果', desc: '查看请求、响应与断言',
                  params: [ {n:'result_id',in:'path',label:'结果ID',type:'number',req:true} ] },
                { key: 'run.downloadShot', method: 'GET', path: '/api/screenshots/{screenshot_id}', name: '下载截图', desc: '下载指定步骤截图文件（在浏览器中打开结果）',
                  params: [ {n:'screenshot_id',in:'path',label:'截图ID',type:'number',req:true} ] },
                { key: 'run.delShot', method: 'DELETE', path: '/api/step-screenshots/{screenshot_id}', name: '删除截图', desc: '删除指定截图文件与记录',
                  params: [ {n:'screenshot_id',in:'path',label:'截图ID',type:'number',req:true} ] },
                { key: 'run.batchDelShots', method: 'POST', path: '/api/ui-results/{result_id}/screenshots/batch-delete', name: '批量删除截图', desc: '一次删除多张截图',
                  params: [ {n:'result_id',in:'path',label:'结果ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'ids',in:'body',label:'截图ID列表',type:'textarea',default:'[1, 2]'} ] }
            ]
        },
        {
            key: 'defects', name: '缺陷跟踪', icon: '◐',
            apis: [
                { key: 'defect.create', method: 'POST', path: '/api/defects', name: '登记缺陷', desc: '创建缺陷记录',
                  params: [ {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'title',in:'body',label:'缺陷标题',req:true}, {n:'description',in:'body',label:'缺陷描述',type:'textarea'}, {n:'assignee',in:'body',label:'负责人'} ] },
                { key: 'defect.list', method: 'GET', path: '/api/defects', name: '查看缺陷列表', desc: '查询缺陷',
                  params: [ {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'status',in:'query',label:'状态',type:'select',options:['','new','fixed','retesting','closed']}, {n:'assignee',in:'query',label:'负责人'} ] },
                { key: 'defect.update', method: 'PUT', path: '/api/defects/{defect_id}', name: '修改缺陷', desc: '更新缺陷状态',
                  params: [ {n:'defect_id',in:'path',label:'缺陷ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'status',in:'body',label:'状态',type:'select',options:['new','fixed','retesting','closed']}, {n:'assignee',in:'body',label:'负责人'} ] },
                { key: 'defect.retest', method: 'POST', path: '/api/defects/{defect_id}/retest', name: '缺陷复测', desc: '发起复测执行',
                  params: [ {n:'defect_id',in:'path',label:'缺陷ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true} ] }
            ]
        },
        {
            key: 'reports', name: '测试报告', icon: '▧',
            apis: [
                { key: 'report.create', method: 'POST', path: '/api/reports', name: '生成报告', desc: '异步生成测试报告',
                  params: [ {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'_raw',in:'body',label:'报告参数(JSON)',type:'textarea',bodyRaw:true,default:'{\n  "name": "测试报告",\n  "run_ids": [1],\n  "export_formats": ["docx", "md"]\n}'} ] },
                { key: 'report.list', method: 'GET', path: '/api/reports', name: '查看报告列表', desc: '查看执行后自动生成的测试报告，支持下载',
                  params: [ {n:'project_id',in:'query',label:'项目ID',type:'number',req:true} ] },
                { key: 'report.get', method: 'GET', path: '/api/reports/{report_id}', name: '查看报告详情', desc: '查看报告正文',
                  params: [ {n:'report_id',in:'path',label:'报告ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true} ] },
                { key: 'report.download', method: 'GET', path: '/api/reports/{report_id}/download', name: '下载报告', desc: '下载 docx / md / html 格式报告（在浏览器中打开结果）',
                  params: [ {n:'report_id',in:'path',label:'报告ID',type:'number',req:true}, {n:'project_id',in:'query',label:'项目ID',type:'number',req:true}, {n:'format',in:'query',label:'格式',type:'select',options:['docx','md','html'],default:'docx'} ] }
            ]
        },
        {
            key: 'dashboard', name: '质量看板', icon: '◔',
            apis: [
                { key: 'dash.get', method: 'GET', path: '/api/projects/{project_id}/dashboard', name: '查看质量看板', desc: '统计通过率与缺陷分布',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true}, {n:'days',in:'query',label:'统计天数',type:'number',default:'30'} ], dashboard: true }
            ]
        },
        {
            key: 'system', name: '系统配置', icon: '⚙',
            apis: [
                { key: 'sys.configs', method: 'GET', path: '/api/model-configs', name: '查看模型配置', desc: '列出 AI 模型配置（管理员）', params: [] },
                { key: 'sys.configSave', method: 'PUT', path: '/api/model-configs', name: '保存模型配置', desc: '新增或修改模型配置（管理员）',
                  params: [ {n:'stage',in:'body',label:'阶段',req:true}, {n:'provider',in:'body',label:'提供商'}, {n:'model_name',in:'body',label:'模型名称'}, {n:'api_key',in:'body',label:'接口密钥',type:'password'}, {n:'temperature',in:'body',label:'温度',type:'number',default:'0.2'} ] }
            ]
        },
        {
            key: 'status', name: '系统状态', icon: '●',
            apis: [
                { key: 'sys.health', method: 'GET', path: '/health', name: '健康检查', desc: '检查平台运行状态', params: [] }
            ]
        }
    ]
};

window.REGISTRY = REGISTRY;
