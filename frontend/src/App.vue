<script setup lang="ts">
import { computed } from 'vue'
import { RouterView, useRoute } from 'vue-router'
import AppLayout from '@/components/AppLayout.vue'

const route = useRoute()
const isStandalone = computed(() => Boolean(route.meta?.standalone))
</script>

<template>
  <RouterView v-if="isStandalone" />
  <AppLayout v-else>
    <RouterView />
  </AppLayout>
</template>
