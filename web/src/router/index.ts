import { createRouter, createWebHistory, type RouteLocationNormalized } from 'vue-router'
import { useUserStore } from '@/stores/user'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      redirect: '/characters',
    },
    {
      path: '/characters',
      name: 'characters',
      component: () => import('@/views/character/CharacterListView.vue'),
      // 游客可访问角色广场
    },
    {
      path: '/chat/:characterId',
      name: 'chat',
      component: () => import('@/views/chat/ChatView.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/auth',
      name: 'auth',
      component: () => import('@/views/auth/AuthView.vue'),
      meta: { guest: true },
    },
    {
      path: '/:pathMatch(.*)*',
      redirect: '/',
    },
  ],
})

// 路由守卫
router.beforeEach((to: RouteLocationNormalized, _from, next) => {
  const userStore = useUserStore()

  // 需要登录但未登录
  if (to.meta.requiresAuth && !userStore.isLoggedIn) {
    next({ name: 'auth', query: { redirect: to.fullPath } })
    return
  }

  // 已登录访问登录页，重定向到首页
  if (to.meta.guest && userStore.isLoggedIn) {
    next({ path: '/' })
    return
  }

  next()
})

export default router
