<template>
  <aside class="vertical-nav" :class="{ mini }">
    <div class="nav-header">
      <!-- A deployment with its own logo shows it instead of the wordmark -->
      <img
        v-if="profileLogo"
        :src="`/${profileLogo}`"
        :alt="profileTitle || ''"
        :title="profileTitle || ''"
        class="profile-logo"
        :class="{ mini }"
      />
      <template v-else>
        <q-icon v-if="mini" name="o_explore" class="nav-item-icon" color="primary" />
        <h1
          v-else
          class="text-subtitle1 text-primary text-weight-bold text-uppercase text-gray-strong q-ma-none text-center logo-title"
        >
          Transition C<q-icon name="o_explore" class="compass-icon" size="xs" />mpass
        </h1>
      </template>
    </div>
    <q-separator color="grey-3" />
    <nav class="nav-content">
      <!-- Sectors Section -->
      <div class="nav-section">
        <template v-for="sector in activeSectors" :key="sector.value">
          <router-link
            :to="getNavigationTarget(sector.value)"
            class="nav-item"
            :class="{ active: isActive(sector.value), disabled: sector.disabled }"
            @click="(e) => handleSectorClick(e, sector.value)"
          >
            <q-icon :name="sector.icon" class="nav-item-icon" />
            <span v-if="!mini" class="nav-item-label">{{ getLabel(sector.label) }}</span>
            <q-icon
              v-if="!mini && (subtabsMap[sector.value]?.length ?? 0) > 0 && !sector.disabled"
              name="expand_more"
              class="expand-icon"
              :class="{ expanded: expandedSections.has(sector.value) }"
              @click.stop.prevent="toggleExpand(sector.value)"
            />
          </router-link>
          <template v-if="!mini && expandedSections.has(sector.value) && !sector.disabled">
            <router-link
              v-for="subtab in subtabsMap[sector.value]"
              :key="subtab.route"
              :to="{ name: sector.value, params: { subtab: subtab.route } }"
              class="sub-nav-item"
              :class="{ active: isSubtabActive(sector.value, subtab.route) }"
            >
              {{ getLabel(subtab.title) }}
            </router-link>
          </template>
        </template>
      </div>
    </nav>
    <q-separator color="grey-3" />
    <!-- Main Pages Section -->
    <div class="nav-section">
      <router-link
        v-for="page in mainPages"
        :key="page.name"
        :to="{ name: page.name }"
        class="nav-item"
        :class="{ active: isActive(page.name) }"
      >
        <q-icon :name="page.icon" class="nav-item-icon" />
        <span v-if="!mini" class="nav-item-label">{{ getLabel(page.label) }}</span>
      </router-link>
    </div>

    <!-- Footer Section -->
    <div v-if="!mini" class="nav-footer">
      <region-flag />
      <language-switcher />
    </div>

    <!-- Collapse Toggle Button -->
    <div class="nav-toggle">
      <q-btn
        flat
        dense
        round
        :icon="mini ? 'chevron_right' : 'chevron_left'"
        size="sm"
        class="toggle-btn"
        @click="emit('toggle')"
      />
    </div>
  </aside>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue';
import { useRoute } from 'vue-router';
import { useI18n } from 'vue-i18n';
import { getTranslatedText, type TranslationObject } from 'src/utils/translationHelpers';
import { useSectorNavigation } from 'src/composables/useSectorNavigation';
import LanguageSwitcher from './LanguageSwitcher.vue';
import RegionFlag from './RegionFlag.vue';
import { getProfileLogo, getProfileTitle } from 'src/utils/region';

const emit = defineEmits<{
  toggle: [];
}>();

const { subtabsMap, availableSectors: activeSectors, getNavigationTarget } = useSectorNavigation();

const profileLogo = computed(() => getProfileLogo());
const profileTitle = computed(() => getProfileTitle());

interface Props {
  mini?: boolean;
}

// eslint-disable-next-line @typescript-eslint/no-unused-vars
const props = withDefaults(defineProps<Props>(), {
  mini: false,
});

const route = useRoute();
const { locale } = useI18n();

// Main pages configuration
const mainPages = [
  { name: 'about', label: { enUS: 'About', frFR: 'À propos', deDE: 'Über' }, icon: 'info' },
  {
    name: 'legal',
    label: { enUS: 'Legal', frFR: 'Mentions légales', deDE: 'Impressum' },
    icon: 'gavel',
  },
];

// Expanded sections state - collapsed by default; subpages are navigated via the subtab bar
const expandedSections = ref<Set<string>>(new Set());

// Helper function to get translated label
const getLabel = (label: string | TranslationObject) => {
  return getTranslatedText(label, locale.value);
};

// Check if a route is active
const isActive = (routeName: string) => {
  return route.name === routeName || route.path.split('/')[1] === routeName;
};

// Check if a subtab is active
const isSubtabActive = (sectorName: string, subtabRoute: string) => {
  return route.name === sectorName && route.params.subtab === subtabRoute;
};

// Toggle expand/collapse for subtabs
const toggleExpand = (sectionName: string) => {
  if (expandedSections.value.has(sectionName)) {
    expandedSections.value.delete(sectionName);
  } else {
    expandedSections.value.add(sectionName);
  }
};

// Handle sector click - toggle expansion
const handleSectorClick = (event: Event, sectorName: string) => {
  const currentSector = route.path.split('/')[1];
  // If we're already on this sector, toggle the expansion
  if (currentSector === sectorName) {
    event.preventDefault();
    toggleExpand(sectorName);
  }
};
</script>

<style lang="scss" scoped>
$text-muted: #6e6e73;
$text-dark: var(--text-strong);
$hover-bg: #f5f5f7;

.vertical-nav {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: #fff;
  overflow: hidden;
  position: relative;
}

.nav-header {
  padding: 1rem;
  display: flex;
  justify-content: center;
  align-items: center;
}

.logo-title {
  display: flex;
  align-items: center;
  justify-content: center;
}

.profile-logo {
  max-width: 100%;
  max-height: 88px;
  object-fit: contain;

  &.mini {
    max-height: 32px;
  }
}

.compass-icon {
  font-size: inherit;
  vertical-align: middle;
}

.nav-content {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
  scrollbar-gutter: stable;

  &::-webkit-scrollbar {
    width: 6px;
  }
  &::-webkit-scrollbar-thumb {
    background: rgba(0, 0, 0, 0.1);
    border-radius: 3px;
  }
}

.nav-section {
  padding: 8px 0;
}

.nav-item {
  display: flex;
  align-items: center;
  padding: 12px 20px;
  color: $text-muted;
  text-decoration: none;
  font-size: 1rem;
  transition: all 150ms;

  &:hover,
  &.active {
    background: $hover-bg;
    color: $text-dark;
    .nav-item-icon {
      opacity: 1;
    }
  }
  &.active {
    font-weight: 500;
  }
  &.disabled {
    opacity: 0.4;
    pointer-events: none;
  }
}

.nav-item-icon {
  width: 24px;
  height: 24px;
  font-size: 24px;
  margin-right: 12px;
  opacity: 0.7;
}

.nav-item-label {
  flex: 1;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.expand-icon {
  font-size: 16px;
  margin-left: auto;
  opacity: 0.5;
  transition: transform 200ms;

  &.expanded {
    transform: rotate(180deg);
  }
}

.sub-nav-item {
  display: block;
  padding: 8px 20px 8px 52px;
  color: var(--text-muted);
  text-decoration: none;
  font-size: 0.9rem;
  line-height: 1.4;

  &:hover,
  &.active {
    color: $text-dark;
  }
  &.active {
    font-weight: 500;
  }
}

.nav-footer {
  padding: 16px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.nav-toggle {
  position: fixed;
  top: 50%;
  right: -12px;
  transform: translateY(-50%);
  z-index: 10;
}

.toggle-btn {
  background: #fff;
  border: 1px solid rgba(0, 0, 0, 0.06);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  color: $text-muted;

  &:hover {
    background: $hover-bg;
    color: $text-dark;
  }
}

.vertical-nav.mini {
  .nav-header {
    padding: 1rem 10px;
  }
  .nav-item {
    justify-content: center;
    padding: 10px;
  }
  .nav-item-icon {
    margin-right: 0;
    opacity: 1;
  }

  .nav-content {
    scrollbar-gutter: initial;
  }
}

@media (max-width: 600px) {
  .nav-header {
    padding: 16px;
  }
  .nav-item {
    padding: 12px 16px;
  }
  .sub-nav-item {
    padding: 10px 16px 10px 48px;
  }
}
</style>
