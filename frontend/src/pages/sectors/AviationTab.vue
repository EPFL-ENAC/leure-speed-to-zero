<template>
  <SectorTab
    sector-name="aviation"
    sector-display-name="aviation"
    :config="aviationConfig"
    data-sector-name="transport"
  />
</template>

<script setup lang="ts">
import aviationConfig from 'config/subtabs/aviation.json';
import SectorTab from 'components/SectorTab.vue';

// Passenger aviation is computed by the model's transport sector, so this page
// charts the transport results.
</script>
