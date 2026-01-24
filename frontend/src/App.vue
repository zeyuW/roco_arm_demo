<template>
  <div class="app-container">
    <main class="app-content">
      <router-view></router-view>
    </main>
  </div>
</template>

<script>
export default {
  name: 'App'
}
</script>

<style>
/* Global Industrial Style Reset */
:root {
  --industrial-dark: #2c3e50;
  --industrial-gray: #95a5a6;
  --industrial-orange: #e67e22;
  --industrial-bg: #ecf0f1;
  --industrial-text: #34495e;
}

body {
  margin: 0;
  font-family: 'Roboto', 'Helvetica Neue', Arial, sans-serif;
  background-color: var(--industrial-bg);
  color: var(--industrial-text);
}

.app-container {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.app-header {
  background-color: var(--industrial-dark);
  color: white;
  padding: 1rem 2rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 2px 4px rgba(0,0,0,0.1);
}

.logo {
  font-weight: bold;
  font-size: 1.5rem;
  letter-spacing: 2px;
  border: 2px solid var(--industrial-orange);
  padding: 0.2rem 0.5rem;
  color: white;
}

nav {
  display: flex;
  gap: 1.5rem;
}

.nav-item {
  text-decoration: none;
  color: var(--industrial-gray);
  font-weight: 500;
  transition: color 0.3s;
  text-transform: uppercase;
  font-size: 0.9rem;
}

.nav-item:hover, .nav-item.router-link-active {
  color: var(--industrial-orange);
}

.app-content {
  flex: 1;
  padding: 2rem;
  max-width: 1600px;
  margin: 0 auto;
  width: 100%;
  box-sizing: border-box;
}
</style>
