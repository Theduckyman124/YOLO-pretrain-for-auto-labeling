import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import LandingView from '@/views/LandingView.vue'
import UploadLabelView from '@/views/UploadLabelView.vue'
import JobsView from '@/views/JobsView.vue'
import InspectorView from '@/views/InspectorView.vue'
import ReviewQueueView from '@/views/ReviewQueueView.vue'
import ObservabilityView from '@/views/ObservabilityView.vue'
import ActiveLearningQueueView from '@/views/ActiveLearningQueueView.vue'
import ActiveLearningResultsView from '@/views/ActiveLearningResultsView.vue'

export const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'landing',
    component: LandingView,
    meta: { standalone: true },
  },
  {
    path: '/landing',
    redirect: '/',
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
  {
    path: '/al/queue',
    name: 'al-queue',
    component: ActiveLearningQueueView,
  },
  {
    path: '/al/results',
    name: 'al-results',
    component: ActiveLearningResultsView,
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

export default router
