import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile, mkdtemp, rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {updateSyncSettingsFile, launchDesktopPetIfEnabled} from '../extension/run-windows.mjs';

test('Đồng bộ cài đặt sync-settings.json và sync-settings.js hoạt động chính xác', async () => {
  const tempDir = await mkdtemp(join(tmpdir(), 'sync-test-'));
  try {
    await updateSyncSettingsFile(tempDir, { syncDesktopPet: true, syncStartupAnimation: true });
    
    // Kiểm tra sync-settings.json
    const jsonRaw = await readFile(join(tempDir, 'sync-settings.json'), 'utf8');
    const data = JSON.parse(jsonRaw);
    assert.equal(data.syncDesktopPet, true);
    assert.equal(data.syncStartupAnimation, true);

    // Kiểm tra sync-settings.js
    const jsRaw = await readFile(join(tempDir, 'sync-settings.js'), 'utf8');
    assert.ok(jsRaw.includes('syncDesktopPet'));
    assert.ok(jsRaw.includes('syncStartupAnimation'));

    // Cập nhật lại
    await updateSyncSettingsFile(tempDir, { syncDesktopPet: false });
    const data2 = JSON.parse(await readFile(join(tempDir, 'sync-settings.json'), 'utf8'));
    assert.equal(data2.syncDesktopPet, false);
    assert.equal(data2.syncStartupAnimation, true);
  } finally {
    await rm(tempDir, { recursive: true, force: true });
  }
});
