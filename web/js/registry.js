/* 功能注册表：左侧导航分组 + 表单字段定义。
   所有字段均与后端 Schema 对齐；不再使用整段 JSON 输入框。 */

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
                  desc: '输入账号密码登录平台',
                  params: [ {n:'username',in:'body',label:'用户名',default:'admin',req:true}, {n:'password',in:'body',label:'密码',type:'password',default:'admin123',req:true} ] },
                { key: 'auth.me', method: 'GET', path: '/api/auth/me', name: '查看当前用户', desc: '查看当前登录账号信息', params: [] },
                { key: 'auth.users', method: 'GET', path: '/api/users', name: '查看用户列表', desc: '列出所有用户账号', params: [] },
                { key: 'auth.userCreate', method: 'POST', path: '/api/users', name: '新建用户',
                  desc: '填写账号信息创建用户',
                  params: [ {n:'username',in:'body',label:'用户名',req:true}, {n:'password',in:'body',label:'密码',type:'password',req:true},
                            {n:'display_name',in:'body',label:'显示名称',req:true},
                            {n:'role',in:'body',label:'角色',type:'select',options:['admin','test_lead','test_engineer'],
                             labels:{'admin':'管理员','test_lead':'测试负责人','test_engineer':'测试工程师'},default:'test_engineer'} ] }
            ]
        },
        {
            key: 'projects', name: '项目与环境', icon: '◫',
            apis: [
                { key: 'proj.list', method: 'GET', path: '/api/projects', name: '查看项目列表', desc: '以卡片形式查看所有项目，可新建、修改、查看和删除',
                  params: [ {n:'page',in:'query',label:'页码',type:'number',default:'1'}, {n:'page_size',in:'query',label:'每页条数',type:'number',default:'20'} ] },
                { key: 'proj.create', method: 'POST', path: '/api/projects', name: '新建项目', desc: '填写项目名称与说明创建项目',
                  params: [ {n:'name',in:'body',label:'项目名称',req:true,placeholder:'例如：云枢智能协同平台 V2.0'},
                            {n:'description',in:'body',label:'项目描述',type:'textarea',placeholder:'简要说明这个项目的测试范围'} ] },
                { key: 'proj.update', method: 'PUT', path: '/api/projects/{project_id}', name: '修改项目', desc: '修改项目名称、描述或状态',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true},
                            {n:'name',in:'body',label:'项目名称'}, {n:'description',in:'body',label:'项目描述',type:'textarea'},
                            {n:'status',in:'body',label:'状态',type:'select',options:['enabled','disabled'],labels:{enabled:'启用',disabled:'停用'}} ] },
                { key: 'proj.delete', method: 'DELETE', path: '/api/projects/{project_id}', name: '删除项目', desc: '删除项目（需先归档数据）',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true} ] },
                { key: 'proj.envs', method: 'GET', path: '/api/projects/{project_id}/envs', name: '查看环境列表', desc: '查看当前项目的测试环境，可新建和修改',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true} ] },
                { key: 'proj.envCreate', method: 'POST', path: '/api/projects/{project_id}/envs', name: '新建环境', desc: '填写环境名称、地址和变量创建测试环境',
                  params: [ {n:'project_id',in:'path',label:'项目ID',type:'number',req:true},
                            {n:'env_name',in:'body',label:'环境名称',req:true,placeholder:'例如：测试环境'},
                            {n:'web_base_url',in:'body',label:'网页基础地址',placeholder:'http://127.0.0.1:3000'},
                            {n:'api_base_url',in:'body',label:'接口基础地址',placeholder:'http://127.0.0.1:8000'},
                            {n:'headless',in:'body',label:'无界面运行',type:'select',options:['1','0'],labels:{'1':'是','0':'否'},default:'1'},
                            {n:'timeout',in:'body',label:'超时时间（秒）',type:'number',default:'30'},
                            {n:'proxy',in:'body',label:'代理地址'},
                            {n:'ssl_verify',in:'body',label:'校验证书',type:'select',options:['1','0'],labels:{'1':'是','0':'否'},default:'1'},
                            {n:'remark',in:'body',label:'备注',type:'textarea'},
                            {n:'default_account',in:'body',label:'默认账号（键和值）',type:'kv',hint:'例如：username / admin'},
                            {n:'env_vars',in:'body',label:'环境变量（键和值）',type:'kv'},
                            {n:'extra_headers',in:'body',label:'额外请求头（键和值）',type:'kv'} ] },
                { key: 'proj.envUpdate', method: 'PUT', path: '/api/envs/{env_id}', name: '修改环境', desc: '修改测试环境的地址与配置',
                  params: [ {n:'env_id',in:'path',label:'环境ID',type:'number',req:true},
                            {n:'env_name',in:'body',label:'环境名称'}, {n:'web_base_url',in:'body',label:'网页基础地址'},
                            {n:'api_base_url',in:'body',label:'接口基础地址'},
                            {n:'headless',in:'body',label:'无界面运行',type:'select',options:['1','0'],labels:{'1':'是','0':'否'}},
                            {n:'timeout',in:'body',label:'超时时间（秒）',type:'number'},
                            {n:'proxy',in:'body',label:'代理地址'},
                            {n:'ssl_verify',in:'body',label:'校验证书',type:'select',options:['1','0'],labels:{'1':'是','0':'否'}},
                            {n:'remark',in:'body',label:'备注',type:'textarea'},
                            {n:'default_account',in:'body',label:'默认账号（键和值）',type:'kv'},
                            {n:'env_vars',in:'body',label:'环境变量（键和值）',type:'kv'},
                            {n:'extra_headers',in:'body',label:'额外请求头（键和值）',type:'kv'} ] },
                { key: 'proj.envCheck', method: 'POST', path: '/api/envs/{env_id}/check', name: '检测环境连通性', desc: '检查环境地址是否可访问',
                  params: [ {n:'env_id',in:'path',label:'环境ID',type:'number',req:true} ] }
            ]
        },
        {
            key: 'requirements', name: '需求与场景', icon: '◈',
            apis: [
                { key: 'req.get', method: 'GET', path: '/api/requirements/{requirement_id}', name: '查看需求详情', desc: '查看需求的原文与解析结果',
                  params: [ {n:'requirement_id',in:'path',label:'需求编号',type:'number',req:true} ] },
                { key: 'req.gen', method: 'POST', path: '/api/requirements/{requirement_id}/generate-cases', name: '按需求生成用例', desc: '根据已提交的需求生成测试用例',
                  params: [ {n:'requirement_id',in:'path',label:'需求编号',type:'number',req:true} ] },
                { key: 'req.task', method: 'GET', path: '/api/generation-tasks/{task_id}', name: '查询生成任务', desc: '按任务编号查询生成进度与结果',
                  params: [ {n:'task_id',in:'path',label:'任务编号',type:'number',req:true} ] },
                { key: 'req.sceneCreate', method: 'POST', path: '/api/projects/{project_id}/scenes', name: '新建页面场景', desc: '登记一个待识别的页面',
                  params: [ {n:'url',in:'body',label:'页面地址',req:true}, {n:'scene_name',in:'body',label:'场景名称'}, {n:'env_id',in:'body',label:'环境编号',type:'number'} ] },
                { key: 'req.scenes', method: 'GET', path: '/api/projects/{project_id}/scenes', name: '查看场景列表', desc: '列出项目下所有页面场景', params: [] },
                { key: 'req.reanalyze', method: 'POST', path: '/api/scenes/{scene_id}/re-analyze', name: '重新识别场景', desc: '重新分析页面场景',
                  params: [ {n:'scene_id',in:'path',label:'场景编号',type:'number',req:true} ] }
            ]
        },
        {
            key: 'apis', name: '接口管理', icon: '⌘',
            apis: [
                { key: 'api.collections', method: 'GET', path: '/api/projects/{project_id}/collections', name: '查看接口集合', desc: '查看项目下的接口分组', params: [] },
                { key: 'api.colCreate', method: 'POST', path: '/api/projects/{project_id}/collections', name: '新建接口集合', desc: '创建接口分组',
                  params: [ {n:'name',in:'body',label:'集合名称',req:true}, {n:'description',in:'body',label:'描述',type:'textarea'} ] },
                { key: 'api.colUpdate', method: 'PUT', path: '/api/collections/{collection_id}', name: '修改接口集合', desc: '修改接口分组',
                  params: [ {n:'collection_id',in:'path',label:'集合编号',type:'number',req:true}, {n:'name',in:'body',label:'集合名称'}, {n:'description',in:'body',label:'描述',type:'textarea'} ] },
                { key: 'api.colDelete', method: 'DELETE', path: '/api/collections/{collection_id}', name: '删除接口集合', desc: '删除接口分组',
                  params: [ {n:'collection_id',in:'path',label:'集合编号',type:'number',req:true} ] },
                { key: 'api.list', method: 'GET', path: '/api/collections/{collection_id}/apis', name: '查看接口列表', desc: '列出集合内的接口定义',
                  params: [ {n:'collection_id',in:'path',label:'集合编号',type:'number',req:true} ] },
                { key: 'api.create', method: 'POST', path: '/api/collections/{collection_id}/apis', name: '新建接口', desc: '逐项填写接口定义',
                  params: [ {n:'collection_id',in:'path',label:'集合编号',type:'number',req:true},
                            {n:'name',in:'body',label:'接口名称',req:true},
                            {n:'method',in:'body',label:'请求方法',type:'select',options:['GET','POST','PUT','DELETE','PATCH'],default:'GET'},
                            {n:'path',in:'body',label:'接口路径',req:true,placeholder:'/api/example'},
                            {n:'body_type',in:'body',label:'请求体类型',type:'select',options:['none','json','form','raw'],default:'none'},
                            {n:'body_content',in:'body',label:'请求体内容',type:'textarea'},
                            {n:'headers',in:'body',label:'请求头（键和值）',type:'kv'},
                            {n:'query_params',in:'body',label:'查询参数（键和值）',type:'kv'} ] },
                { key: 'api.update', method: 'PUT', path: '/api/apis/{api_id}', name: '修改接口', desc: '修改接口定义',
                  params: [ {n:'api_id',in:'path',label:'接口编号',type:'number',req:true},
                            {n:'name',in:'body',label:'接口名称'},
                            {n:'method',in:'body',label:'请求方法',type:'select',options:['GET','POST','PUT','DELETE','PATCH']},
                            {n:'path',in:'body',label:'接口路径'},
                            {n:'body_type',in:'body',label:'请求体类型',type:'select',options:['none','json','form','raw']},
                            {n:'body_content',in:'body',label:'请求体内容',type:'textarea'},
                            {n:'headers',in:'body',label:'请求头（键和值）',type:'kv'},
                            {n:'query_params',in:'body',label:'查询参数（键和值）',type:'kv'} ] },
                { key: 'api.delete', method: 'DELETE', path: '/api/apis/{api_id}', name: '删除接口', desc: '删除接口定义',
                  params: [ {n:'api_id',in:'path',label:'接口编号',type:'number',req:true} ] },
                { key: 'api.import', method: 'POST', path: '/api/projects/{project_id}/apis/import', name: '导入接口文档', desc: '粘贴 OpenAPI/Swagger 文档批量导入',
                  params: [ {n:'source',in:'body',label:'来源',type:'select',options:['paste','openapi_url'],labels:{paste:'粘贴文档内容',openapi_url:'文档地址'},default:'paste'},
                            {n:'location',in:'body',label:'文档地址（来源为地址时填写）'},
                            {n:'collection_name',in:'body',label:'导入到的集合名称'},
                            {n:'content',in:'body',label:'文档内容',type:'textarea',req:true} ] },
                { key: 'api.debug', method: 'POST', path: '/api/apis/debug', name: '调试接口', desc: '按填写的地址与参数发送一次请求',
                  params: [ {n:'method',in:'body',label:'请求方法',type:'select',options:['GET','POST','PUT','DELETE','PATCH'],default:'GET'},
                            {n:'base_url',in:'body',label:'基础地址'},
                            {n:'url',in:'body',label:'接口路径或完整地址',req:true},
                            {n:'headers',in:'body',label:'请求头（键和值）',type:'kv'},
                            {n:'query_params',in:'body',label:'查询参数（键和值）',type:'kv'},
                            {n:'body',in:'body',label:'请求体内容',type:'textarea'},
                            {n:'timeout',in:'body',label:'超时时间（秒）',type:'number',default:'15'},
                            {n:'ssl_verify',in:'body',label:'校验证书',type:'checkbox',default:true} ] }
            ]
        },
        {
            key: 'cases', name: '测试用例', icon: '☑',
            apis: [
                { key: 'case.list', method: 'GET', path: '/api/projects/{project_id}/cases', name: '查看用例列表', desc: '以表格查看用例，可查看每条用例的完整字段并直接发起执行', params: [] },
                { key: 'case.create', method: 'POST', path: '/api/projects/{project_id}/cases', name: '新建用例', desc: '逐项填写用例名称、类型、步骤和预期结果',
                  params: [ {n:'case_name',in:'body',label:'用例名称',req:true},
                            {n:'case_type',in:'body',label:'用例类型',type:'select',options:['ui','api'],labels:{ui:'界面用例',api:'接口用例'},default:'ui',req:true},
                            {n:'priority',in:'body',label:'优先级',type:'select',options:['P0','P1','P2'],default:'P2'},
                            {n:'precondition',in:'body',label:'前置条件',type:'textarea'},
                            {n:'steps',in:'body',label:'操作步骤（每行一步）',type:'steps'},
                            {n:'expected',in:'body',label:'预期结果',type:'textarea',req:true},
                            {n:'assertions',in:'body',label:'接口断言（逐条填写）',type:'assertions',hint:'接口用例可填写，界面用例可留空'},
                            {n:'tags',in:'body',label:'标签（每行一个）',type:'lines'},
                            {n:'requirement_id',in:'body',label:'关联需求编号',type:'number'},
                            {n:'scene_id',in:'body',label:'关联场景编号',type:'number'},
                            {n:'api_info_id',in:'body',label:'关联接口编号',type:'number'},
                            {n:'depends_case_id',in:'body',label:'依赖用例编号',type:'number'} ] },
                { key: 'case.gen', method: 'POST', path: '/api/projects/{project_id}/cases/generate', name: 'AI 生成用例', desc: '填写需求要点后异步生成界面用例',
                  params: [ {n:'text_content',in:'body',label:'需求内容',type:'textarea',req:true,placeholder:'把需求描述粘贴到这里'},
                            {n:'module',in:'body',label:'所属模块'},
                            {n:'objective',in:'body',label:'测试目标'},
                            {n:'test_points',in:'body',label:'测试要点（每行一个）',type:'lines'},
                            {n:'business_rules',in:'body',label:'业务规则（每行一个）',type:'lines'} ] },
                { key: 'case.update', method: 'PUT', path: '/api/cases/{case_id}', name: '修改用例', desc: '修改用例信息并自动保存历史版本',
                  params: [ {n:'case_id',in:'path',label:'用例编号',type:'number',req:true},
                            {n:'case_name',in:'body',label:'用例名称'},
                            {n:'priority',in:'body',label:'优先级',type:'select',options:['P0','P1','P2']},
                            {n:'precondition',in:'body',label:'前置条件',type:'textarea'},
                            {n:'steps',in:'body',label:'操作步骤（每行一步）',type:'steps'},
                            {n:'expected',in:'body',label:'预期结果',type:'textarea'},
                            {n:'assertions',in:'body',label:'接口断言（逐条填写）',type:'assertions'},
                            {n:'tags',in:'body',label:'标签（每行一个）',type:'lines'},
                            {n:'depends_case_id',in:'body',label:'依赖用例编号',type:'number'},
                            {n:'change_note',in:'body',label:'修改说明',type:'textarea'} ] },
                { key: 'case.versions', method: 'GET', path: '/api/cases/{case_id}/versions', name: '查看用例版本', desc: '查看用例的历史版本',
                  params: [ {n:'case_id',in:'path',label:'用例编号',type:'number',req:true} ] },
                { key: 'case.rollback', method: 'POST', path: '/api/cases/{case_id}/rollback', name: '回滚用例版本', desc: '恢复到指定历史版本',
                  params: [ {n:'case_id',in:'path',label:'用例编号',type:'number',req:true}, {n:'version',in:'query',label:'目标版本号',type:'number',req:true} ] },
                { key: 'case.review', method: 'POST', path: '/api/cases/{case_id}/review', name: '评审用例', desc: '通过或驳回用例',
                  params: [ {n:'case_id',in:'path',label:'用例编号',type:'number',req:true},
                            {n:'decision',in:'body',label:'评审结论',type:'select',options:['approved','rejected'],labels:{approved:'通过',rejected:'驳回'},default:'approved'},
                            {n:'comment',in:'body',label:'评审意见',type:'textarea'} ] }
            ]
        },
        {
            key: 'suites', name: '测试套件', icon: '▤',
            apis: [
                { key: 'suite.list', method: 'GET', path: '/api/projects/{project_id}/suites', name: '查看套件列表', desc: '列出所有测试套件', params: [] },
                { key: 'suite.create', method: 'POST', path: '/api/projects/{project_id}/suites', name: '新建套件', desc: '填写套件名称与类型创建套件',
                  params: [ {n:'name',in:'body',label:'套件名称',req:true},
                            {n:'suite_type',in:'body',label:'套件类型',type:'select',
                             options:['smoke','regression','api_only','mixed'],
                             labels:{smoke:'冒烟测试',regression:'回归测试',api_only:'仅接口',mixed:'混合'},default:'smoke'},
                            {n:'items',in:'body',label:'包含用例编号（每行一个）',type:'ints',map:'caseIdsToItems'} ] },
                { key: 'suite.update', method: 'PUT', path: '/api/suites/{suite_id}', name: '修改套件', desc: '修改套件名称和类型',
                  params: [ {n:'suite_id',in:'path',label:'套件编号',type:'number',req:true}, {n:'name',in:'body',label:'套件名称'},
                            {n:'suite_type',in:'body',label:'套件类型',type:'select',options:['smoke','regression','api_only','mixed'],
                             labels:{smoke:'冒烟测试',regression:'回归测试',api_only:'仅接口',mixed:'混合'}} ] },
                { key: 'suite.items', method: 'PUT', path: '/api/suites/{suite_id}/items', name: '配置套件用例', desc: '勾选要加入套件的测试用例',
                  params: [ {n:'suite_id',in:'path',label:'套件编号',type:'number',req:true}, {n:'items',in:'body',label:'包含用例',type:'caseMulti',map:'caseIdsToItems'} ] }
            ]
        },
        {
            key: 'runs', name: '执行与证据', icon: '▶',
            apis: [
                { key: 'run.create', method: 'POST', path: '/api/runs', name: '发起执行', desc: '勾选测试用例后直接执行，完成后自动生成报告', params: [] },
                { key: 'run.list', method: 'GET', path: '/api/runs', name: '查看执行记录', desc: '以表格查看历史执行批次并查看每条用例结果', params: [] },
                { key: 'run.get', method: 'GET', path: '/api/runs/{run_id}', name: '查看执行详情', desc: '查看批次状态与统计',
                  params: [ {n:'run_id',in:'path',label:'批次编号',type:'number',req:true} ] },
                { key: 'run.retry', method: 'POST', path: '/api/runs/{run_id}/retry', name: '重试失败用例', desc: '重新执行失败用例',
                  params: [ {n:'run_id',in:'path',label:'批次编号',type:'number',req:true} ] },
                { key: 'run.results', method: 'GET', path: '/api/runs/{run_id}/results', name: '查看批次结果', desc: '查看每条用例的结果，可登记缺陷',
                  params: [ {n:'run_id',in:'path',label:'批次编号',type:'number',req:true} ] },
                { key: 'run.uiResult', method: 'GET', path: '/api/ui-results/{result_id}', name: '查看界面用例结果', desc: '查看单条界面用例的执行详情',
                  params: [ {n:'result_id',in:'path',label:'结果编号',type:'number',req:true} ] },
                { key: 'run.shots', method: 'GET', path: '/api/ui-results/{result_id}/screenshots', name: '查看步骤截图', desc: '列出截图记录',
                  params: [ {n:'result_id',in:'path',label:'结果编号',type:'number',req:true} ] },
                { key: 'run.apiResult', method: 'GET', path: '/api/api-results/{result_id}', name: '查看接口结果', desc: '查看请求、响应与断言',
                  params: [ {n:'result_id',in:'path',label:'结果编号',type:'number',req:true} ] },
                { key: 'run.downloadShot', method: 'GET', path: '/api/screenshots/{screenshot_id}', name: '下载截图', desc: '下载指定步骤的截图文件',
                  params: [ {n:'screenshot_id',in:'path',label:'截图编号',type:'number',req:true} ] },
                { key: 'run.delShot', method: 'DELETE', path: '/api/step-screenshots/{screenshot_id}', name: '删除截图', desc: '删除指定截图文件与记录',
                  params: [ {n:'screenshot_id',in:'path',label:'截图编号',type:'number',req:true} ] },
                { key: 'run.batchDelShots', method: 'POST', path: '/api/ui-results/{result_id}/screenshots/batch-delete', name: '批量删除截图', desc: '按编号批量删除截图',
                  params: [ {n:'result_id',in:'path',label:'结果编号',type:'number',req:true}, {n:'ids',in:'body',label:'截图编号（每行一个）',type:'ints',req:true} ] }
            ]
        },
        {
            key: 'defects', name: '缺陷跟踪', icon: '◐',
            apis: [
                { key: 'defect.create', method: 'POST', path: '/api/defects', name: '登记缺陷', desc: '选择一条失败的测试结果登记缺陷',
                  params: [ {n:'case_result_id',in:'body',label:'关联测试结果',type:'resultSelect',req:true},
                            {n:'title',in:'body',label:'缺陷标题',req:true},
                            {n:'description',in:'body',label:'缺陷描述',type:'textarea'} ] },
                { key: 'defect.list', method: 'GET', path: '/api/defects', name: '查看缺陷列表', desc: '查看缺陷并修改状态',
                  params: [ {n:'status',in:'query',label:'状态',type:'select',options:['','new','fixed','retesting','closed'],
                             labels:{new:'新建',fixed:'已修复',retesting:'复测中',closed:'已关闭'}}, {n:'assignee',in:'query',label:'负责人'} ] },
                { key: 'defect.update', method: 'PUT', path: '/api/defects/{defect_id}', name: '修改缺陷', desc: '修改缺陷标题、状态和负责人',
                  params: [ {n:'defect_id',in:'path',label:'缺陷编号',type:'number',req:true}, {n:'title',in:'body',label:'缺陷标题'},
                            {n:'status',in:'body',label:'状态',type:'select',options:['new','fixed','retesting','closed'],
                             labels:{new:'新建',fixed:'已修复',retesting:'复测中',closed:'已关闭'}},
                            {n:'assignee',in:'body',label:'负责人'} ] },
                { key: 'defect.retest', method: 'POST', path: '/api/defects/{defect_id}/retest', name: '缺陷复测', desc: '发起复测执行',
                  params: [ {n:'defect_id',in:'path',label:'缺陷编号',type:'number',req:true} ] }
            ]
        },
        {
            key: 'reports', name: '测试报告', icon: '▧',
            apis: [
                { key: 'report.create', method: 'POST', path: '/api/reports', name: '生成报告', desc: '选择统计范围与导出格式生成报告',
                  params: [ {n:'report_name',in:'body',label:'报告名称',placeholder:'留空则自动生成'},
                            {n:'scope_type',in:'body',label:'统计范围',type:'select',
                             options:['project','selected_runs','selected_cases'],
                             labels:{project:'整个项目',selected_runs:'指定执行批次',selected_cases:'指定测试用例'},default:'project'},
                            {n:'scope_ids',in:'body',label:'范围编号（每行一个，选整个项目时留空）',type:'ints'},
                            {n:'export_formats',in:'body',label:'导出格式',type:'multiSelect',options:['docx','md','html'],
                             labels:{docx:'Word 文档',md:'Markdown',html:'网页'},default:['docx','md','html']} ] },
                { key: 'report.list', method: 'GET', path: '/api/reports', name: '查看报告列表', desc: '查看执行后自动生成的报告并下载', params: [] },
                { key: 'report.get', method: 'GET', path: '/api/reports/{report_id}', name: '查看报告详情', desc: '查看报告的正文内容',
                  params: [ {n:'report_id',in:'path',label:'报告编号',type:'number',req:true} ] },
                { key: 'report.download', method: 'GET', path: '/api/reports/{report_id}/download', name: '下载报告', desc: '下载指定格式的报告文件',
                  params: [ {n:'report_id',in:'path',label:'报告编号',type:'number',req:true},
                            {n:'format',in:'query',label:'格式',type:'select',options:['docx','md','html'],
                             labels:{docx:'Word 文档',md:'Markdown',html:'网页'},default:'docx'} ] }
            ]
        },
        {
            key: 'dashboard', name: '质量看板', icon: '◔',
            apis: [
                { key: 'dash.get', method: 'GET', path: '/api/projects/{project_id}/dashboard', name: '查看质量看板', desc: '统计通过率与缺陷分布',
                  params: [ {n:'days',in:'query',label:'统计天数',type:'number',default:'30'} ] }
            ]
        },
        {
            key: 'system', name: '系统配置', icon: '⚙',
            apis: [
                { key: 'sys.configs', method: 'GET', path: '/api/model-configs', name: '查看模型配置', desc: '查看 AI 模型配置（密钥脱敏显示）', params: [] },
                { key: 'sys.configSave', method: 'PUT', path: '/api/model-configs', name: '保存模型配置', desc: '逐项填写模型配置信息',
                  params: [ {n:'stage',in:'body',label:'使用阶段',type:'select',req:true,
                             options:['requirement_analysis','case_gen','scene_recognize','api_case_gen','api_assert','ui_assert','failure_analysis','report_gen'],
                             labels:{requirement_analysis:'需求分析',case_gen:'用例生成',scene_recognize:'场景识别',
                                     api_case_gen:'接口用例生成',api_assert:'接口断言',ui_assert:'界面结果判定',
                                     failure_analysis:'失败分析',report_gen:'报告生成'}},
                            {n:'provider',in:'body',label:'服务商'}, {n:'model_name',in:'body',label:'模型名称'},
                            {n:'api_key',in:'body',label:'接口密钥',type:'password'},
                            {n:'temperature',in:'body',label:'温度',type:'number',default:'0.2'},
                            {n:'max_tokens',in:'body',label:'最大输出字数',type:'number',default:'2000'} ] }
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
