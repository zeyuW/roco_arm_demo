# Roco Arm Frontend

基于 Web 的机械臂控制台前端（Vite + Vue 3），通过 MQTT JSON-RPC 与后端/ROS2 系统交互，并使用 Three.js + URDF Loader 渲染机械臂模型。

## 技术栈

- Vue 3 + Vue Router
- Vite 5
- MQTT（浏览器 WebSocket 连接）
- Three.js + urdf-loader
- Vitest + jsdom（单元测试环境）

## 本地开发

### 1) 安装依赖

```bash
cd frontend
npm install
```

### 2) 配置环境变量

```bash
cp .env.example .env.development
```

根据你的环境修改 `.env.development`：

- `VITE_HTTP_SERVER`：HTTP 服务地址（如有使用）
- `VITE_MQTT_SERVER`：MQTT Broker WebSocket 地址

### 3) 启动开发服务器

```bash
npm run dev
```

### 4) 构建与预览

```bash
npm run build
npm run preview
```

### 5) 运行测试

```bash
npm run test
```

## 项目结构

```
frontend
├─ styles/
│  ├─ theme.css              # 主题变量（颜色、字体等）
│  ├─ global.css             # 全局样式（reset、布局等）
│  └─ components/            # 组件级样式（按模块组织）
├─ src/
│  ├─ app/                   # 应用级入口与基础设施
│  │  ├─ main.js             # 入口（挂载 App、注册路由/插件）
│  │  ├─ App.vue             # 根组件
│  │  └─ router/             # 路由定义
│  ├─ pages/                 # 页面级组件
│  ├─ components/            # 可复用 UI 组件
│  ├─ api/                   # 通信封装（MQTT/HTTP 等）
│  └─ utils/                 # 工具与配置读取
└─ public/                   # 静态资源（URDF/STL 等）
```

## 多环境配置说明

Vite 会按模式自动加载对应文件：

- 开发：`.env.development`
- 生产构建：`.env.production`
- 测试：`.env.test`

环境变量文件已在仓库忽略规则中设置为不提交（保留 `.env.example` 作为模板），避免敏感信息进入版本控制。

## 构建与部署

本项目构建产物为静态文件：

- 执行 `npm run build` 生成 `dist/`
- 将 `dist/` 部署到任意静态站点服务（Nginx、Caddy、对象存储静态托管等）
- 运行时确保浏览器可以访问 `VITE_MQTT_SERVER` 所指向的 WebSocket 地址

## 代码规范与提交约定

- 建议使用 Prettier/ESLint 进行格式化与静态检查（后续可在此项目中补齐配置与脚本）
- 提交信息建议采用 Conventional Commits，例如：
  - `feat: add joint limit validation`
  - `fix: reconnect mqtt on disconnect`
  - `refactor: split arm control page`

