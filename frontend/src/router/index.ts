import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import UploadLabelView from '@/views/UploadLabelView.vue'
import JobsView from '@/views/JobsView.vue'
import InspectorView from '@/views/InspectorView.vue'
import ReviewQueueView from '@/views/ReviewQueueView.vue'
import ObservabilityView from '@/views/ObservabilityView.vue'

export const routes: RouteRecordRaw[] = [
  {
    path: '/',
    redirect: '/upload',
  },
  {
    path: '/upload',
    name: 'upload',
    component: UploadLabelView,
  },
  {
    path: '/datasets',
    redirect: '/upload',
  },
  {
    path: '/jobs',
    name: 'jobs',
    component: JobsView,
  },
  {
    path: '/inspector',
    name: 'inspector',
    component: InspectorView,
  },
  {
    path: '/review-queue',
    name: 'review-queue',
    component: ReviewQueueView,
  },
  {
    path: '/observability',
    name: 'observability',
    component: ObservabilityView,
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
