import type { RouteRecordRaw } from 'vue-router';
import { getProfileSectors } from 'src/utils/region';

const routes: RouteRecordRaw[] = [
  // Redirect root to the first sector this deployment shows
  {
    path: '/',
    redirect: () => {
      const sectors = getProfileSectors();
      return `/${sectors[0] ?? 'overall'}`;
    },
  },

  // Main Layout Routes (About, Legal)
  {
    path: '/',
    component: () => import('layouts/MainLayout.vue'),
    children: [
      {
        path: 'about',
        name: 'about',
        component: () => import('src/pages/AboutPage.vue'),
      },
      {
        path: 'legal',
        name: 'legal',
        component: () => import('src/pages/LegalPage.vue'),
      },
    ],
  },

  // Dashboard Layout Routes (Application)
  {
    path: '/',
    component: () => import('layouts/DashboardLayout.vue'),
    children: [
      {
        path: 'buildings/:subtab?',
        name: 'buildings',
        component: () => import('src/pages/sectors/BuildingsTab.vue'),
      },
      {
        path: 'transport/:subtab?',
        name: 'transport',
        component: () => import('src/pages/sectors/TransportTab.vue'),
      },
      {
        path: 'aviation/:subtab?',
        name: 'aviation',
        component: () => import('src/pages/sectors/AviationTab.vue'),
      },
      {
        path: 'energy/:subtab?',
        name: 'energy',
        component: () => import('pages/EnergyTab.vue'),
      },
      {
        path: 'forestry/:subtab?',
        name: 'forestry',
        component: () => import('src/pages/sectors/ForestryTab.vue'),
      },
      {
        path: 'industry/:subtab?',
        name: 'industry',
        component: () => import('src/pages/sectors/IndustryTab.vue'),
      },
      {
        path: 'agriculture/:subtab?',
        name: 'agriculture',
        component: () => import('src/pages/sectors/AgricultureTab.vue'),
      },
      {
        path: 'dietary-habits/:subtab?',
        name: 'dietary-habits',
        component: () => import('src/pages/sectors/DietaryHabitsTab.vue'),
      },
      {
        path: 'true-cost/:subtab?',
        name: 'true-cost',
        component: () => import('src/pages/sectors/TrueCostTab.vue'),
      },
      {
        path: 'population/:subtab?',
        name: 'population',
        component: () => import('src/pages/sectors/PopulationTab.vue'),
      },
      {
        path: 'pathway-comparison/:subtab?',
        name: 'pathway-comparison',
        component: () => import('src/pages/sectors/PathwayComparisonTab.vue'),
      },
      {
        path: 'production/:subtab?',
        name: 'production',
        component: () => import('src/pages/sectors/ProductionTab.vue'),
      },
      {
        path: 'overall/:subtab?',
        name: 'overall',
        component: () => import('src/pages/sectors/OverallTab.vue'),
      },
      {
        path: 'lca/:subtab?',
        name: 'lca',
        component: () => import('src/pages/sectors/LcaTab.vue'),
      },
    ],
  },

  // Always leave this as last one,
  // but you can also remove it
  {
    path: '/:catchAll(.*)*',
    component: () => import('pages/ErrorNotFound.vue'),
  },
];

export default routes;
