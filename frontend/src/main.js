import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import { installGrow } from './lib/grow'
import './theme/schemes.css'
import './style.css'

// V4b: a tile grows into what it opens, and Back shrinks it home (View Transitions; nothing under reduced motion).
installGrow(router)

createApp(App).use(router).mount('#app')
