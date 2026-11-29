import { test } from 'node:test';
import assert from 'node:assert/strict';
import { parseGalileoSummary, parseNavigationDatasets, parseVisibility } from '../src/api/galileo.ts';

// Isolated synthetic contract fixtures; never shipped as application observations.
const summary = () => ({dataset_id:'historical',label:'Modelled Galileo satellite geometry from broadcast ephemerides.',start_utc:'2025-12-27T20:00:00Z',end_utc:'2025-12-27T20:00:00Z',observer:{longitude:23,latitude:61,ellipsoidal_height_m:0,reference_frame:'Synthetic test'},elevation_mask_deg:10,numerical_validation:'Synthetic test only',limitations:['Synthetic test only'],summary:{analysed_epoch_count:1,unavailable_epoch_count:1,geometry_unavailable_epoch_count:1,at_least_four_visible_percent:0,predicted_visible_satellites:{minimum:0,maximum:0,mean:0},PDOP:null,HDOP:null}});
test('missing modelled geometry stays null and is not fabricated as zero accuracy',()=>{
  assert.equal(parseGalileoSummary(summary()).summary.PDOP,null);
  assert.deepEqual(parseVisibility({epochs:[{timestamp_utc:'2025-12-27T20:00:00Z',visible_satellites:0,geometry:null,satellites:[]} ]})[0].geometry,null);
});
test('nonfinite geometry and unsupported labels fail production parsing',()=>{
  assert.throws(()=>parseGalileoSummary({...summary(),label:'Live receiver fix'}));
  const invalid=summary();invalid.summary.at_least_four_visible_percent=NaN;
  assert.throws(()=>parseGalileoSummary(invalid));
  assert.throws(()=>parseVisibility({epochs:[{timestamp_utc:'2025-12-27T20:00:00Z',visible_satellites:4,geometry:{PDOP:Infinity},satellites:[]}]}));
});
test('navigation metadata retains genuine source identities and rejects fake satellite IDs',()=>{
  const d={dataset_id:'recent',provider:'Synthetic test only',record_count:1,satellite_ids:['E01'],record_start_gst:'synthetic',record_end_gst:'synthetic',license:null,redistribution_status:'Synthetic test only'};
  assert.equal(parseNavigationDatasets({datasets:[d]})[0].satellite_ids[0],'E01');
  assert.throws(()=>parseNavigationDatasets({datasets:[{...d,satellite_ids:['G01']}]}));
});
