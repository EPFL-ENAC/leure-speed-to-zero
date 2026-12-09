import { levers } from 'src/config/levers';

export interface PathWay {
  title: string;
  description: string;
  values: Record<string, number>;
}

export const ExamplePathways: PathWay[] = [
  {
    title: 'Past trends',
    description:
      'This scenario portraits an Europe in which both behavioural change and technologies and fuels largely evolve following past observed trends. Travel demand continues to rise and so does the amount of living residential are per person. Diets change very little apart from the slow decline in Bovine meat and a moderate shift towards eating more vegetables. The number of appliances per household increases and so does the demand for packaging. On the technology side, although cars become 20% more fuel efficient by 2050, sales of vehicles with internal combustion engines make up 98% of new car sales. The renovation rate of buildings tops at 1% a year and the depth of renovation is shallow. In Industry energy efficient gain top at 5% in 2050.',
    values: {
      lever_pkm: 1,
      'lever_passenger_modal-share': 1,
      lever_passenger_occupancy: 1,
      'lever_passenger_utilization-rate': 1,
      'lever_floor-intensity': 1,
      'lever_floor-area-fraction': 1,
      'lever_heatcool-behaviour': 1,
      'lever_appliance-own': 1,
      'lever_appliance-use': 1,
      'lever_kcal-req': 1,
      lever_diet: 1,
      lever_paperpack: 1,
      'lever_product-substitution-rate': 1,
      lever_fwaste: 1,
      lever_freight_tkm: 1,
      'lever_passenger_veh-efficiency_new': 1,
      'lever_passenger_technology-share_new': 1,
      'lever_freight_vehicle-efficiency_new': 1,
      'lever_freight_technology-share_new': 1,
      'lever_freight_modal-share': 1,
      'lever_freight_utilization-rate': 1,
      'lever_fuel-mix': 1,
      'lever_building-renovation-rate': 1,
      'lever_district-heating-share': 1,
      'lever_heating-technology-fuel': 1,
      'lever_heating-efficiency': 1,
      'lever_appliance-efficiency': 1,
      'lever_material-efficiency': 1,
      'lever_material-switch': 1,
      'lever_technology-share': 1,
      'lever_technology-development': 1,
      'lever_energy-carrier-mix': 1,
      lever_cc: 1,
      lever_ccus: 1,
      'lever_climate-smart-crop': 2,
      'lever_climate-smart-livestock': 2,
      'lever_bioenergy-capacity': 1,
      'lever_alt-protein': 1,
      'lever_climate-smart-forestry': 1,
      'lever_land-man': 1,
      'lever_biomass-hierarchy': 2,
      lever_biodiversity: 1,
      'lever_land-prioritisation': 1,
      lever_pop: 2.1,
      'lever_ruminant-feed': 1,
      'lever_ems-after-2050': 1,
      'lever_food-net-import': 2,
      'lever_product-net-import': 2,
      'lever_material-net-import': 2,
      lever_temp: 1,
      'lever_harvest-rate': 1,
    },
  },
  {
    title: 'Schwyz Climate Plan Goals',
    description:
      'Fossil-free heating, new passenger tech, solar and wind at level 4; all other levers at level 1.',
    values: {
      ...Object.fromEntries(levers.map((l) => [l.code, 1])),
      'lever_heating-technology-fuel': 4,
      'lever_passenger_technology-share_new': 2,
      'lever_pv-capacity': 4,
      'lever_onshore-wind-capacity': 4,
    },
  },
];
