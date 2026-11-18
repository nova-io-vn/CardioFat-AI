const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('clients/web/assets/app.js','utf8');
const start = source.indexOf('function importReportText(');
const end = source.indexOf('function uploadFolder(',start);
const context={};
vm.runInNewContext(source.slice(start,end),context);
const text=context.importReportText({uploaded_file_count:188,valid_file_count:0,rejected_file_count:188,
  issue_counts:{VOLUME_SIZE_LIMIT:1},series_results:[{instance_count:188,
    issue_codes:['VOLUME_SIZE_LIMIT'],volume_voxel_count:49283072,max_volume_voxels:25000000}]});
assert.ok(text.includes('49.283.072'));
assert.ok(text.includes('25.000.000'));
assert.ok(text.includes('giới hạn tài nguyên'));
assert.ok(!text.includes('undefined'));
const mixed=context.importReportText({uploaded_file_count:7,valid_file_count:3,rejected_file_count:4,
  issue_counts:{VOLUME_SIZE_LIMIT:1},series_results:[{instance_count:4,
    issue_codes:['VOLUME_SIZE_LIMIT'],volume_voxel_count:16,max_volume_voxels:12}]});
assert.ok(mixed.includes('Hợp lệ 3')); assert.ok(mixed.includes('Không nạp 4'));
assert.ok(context.importReportText({uploaded_file_count:1,issue_counts:{INVALID_INSTANCE_UID:1}})
  .includes('UID DICOM không hợp lệ'));
console.log('PASS: import feedback distinguishes bounded resource rejection from invalid DICOM and explains partial imports');
