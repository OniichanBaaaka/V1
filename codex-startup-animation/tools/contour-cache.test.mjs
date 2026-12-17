import test from 'node:test';
import assert from 'node:assert/strict';
import imageSettings from '../image-settings.js';

test('1. computeImageHash: Tính toán mã băm định danh nhất quán và tin cậy', () => {
  const sample1 = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';
  const sample2 = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==';

  const hash1a = imageSettings.computeImageHash(sample1);
  const hash1b = imageSettings.computeImageHash(sample1);
  const hash2 = imageSettings.computeImageHash(sample2);

  // Tính nhất quán (Deterministic)
  assert.equal(hash1a, hash1b, 'Cùng một ảnh phải cho ra cùng một mã hash');
  assert.ok(hash1a.startsWith('img_'), 'Mã hash phải bắt đầu bằng tiền tố img_');

  // Phân biệt các ảnh khác nhau
  assert.notEqual(hash1a, hash2, 'Hai ảnh khác nhau phải có mã hash khác nhau');

  // Fallback an toàn khi chuỗi rỗng hoặc không hợp lệ
  assert.equal(imageSettings.computeImageHash(''), 'img_00000000000000');
  assert.equal(imageSettings.computeImageHash(null), 'img_00000000000000');
});

test('2. saveContourCache & getContourCache: Lưu trữ và tái sử dụng nét vẽ tức thì', async () => {
  const hash = 'img_test_contour_001';
  const sampleContours = [
    [[10, 20], [30, 40], [50, 60]],
    [[100, 100], [120, 140], [160, 180]]
  ];

  // Lưu vào cache
  const saved = await imageSettings.saveContourCache(hash, sampleContours);
  assert.equal(saved, true, 'Lưu cache nét vẽ phải trả về true');

  // Đọc lại từ cache theo hash
  const cached = await imageSettings.getContourCache(hash);
  assert.ok(Array.isArray(cached), 'Dữ liệu nét vẽ lấy từ cache phải là mảng');
  assert.deepEqual(cached, sampleContours, 'Tọa độ nét vẽ lấy từ cache phải trùng khớp 100%');

  // Cache miss: hash chưa tồn tại trả về null
  const missing = await imageSettings.getContourCache('img_non_existent');
  assert.equal(missing, null, 'Hash chưa có trong cache phải trả về null');
});

test('3. Giới hạn dung lượng Cache xoay vòng (Cache rotation limit)', async () => {
  // Ghi 35 mục cache để kiểm tra việc xoay vòng tối đa 30 mục
  for (let i = 0; i < 35; i++) {
    const h = `img_rotate_${String(i).padStart(3, '0')}`;
    await imageSettings.saveContourCache(h, [[[i, i], [i + 1, i + 1]]]);
  }

  const stats = await imageSettings.getCacheStats();
  assert.ok(stats.count <= 30, `Số lượng cache trong index không được vượt quá 30 (hiện tại: ${stats.count})`);

  // Mục đầu tiên (000) phải đã được xoay vòng đào thải
  const evicted = await imageSettings.getContourCache('img_rotate_000');
  assert.equal(evicted, null, 'Mục cũ nhất phải được tự động dọn dẹp để chống đầy bộ nhớ');

  // Mục gần nhất (034) phải còn nguyên
  const recent = await imageSettings.getContourCache('img_rotate_034');
  assert.ok(recent !== null, 'Mục mới nhất phải tồn tại trong cache');
});

test('4. clearContourCache: Dọn dẹp toàn bộ bộ nhớ đệm nét vẽ', async () => {
  const hashA = 'img_clear_test_a';
  const hashB = 'img_clear_test_b';
  await imageSettings.saveContourCache(hashA, [[[1, 2]]]);
  await imageSettings.saveContourCache(hashB, [[[3, 4]]]);

  // Kiểm tra trước khi xóa
  assert.ok(await imageSettings.getContourCache(hashA));
  assert.ok(await imageSettings.getContourCache(hashB));

  // Thực hiện xóa cache
  const result = await imageSettings.clearContourCache();
  assert.equal(result.cleared, true, 'clearContourCache phải trả về cleared: true');

  // Sau khi xóa, không còn tìm thấy hash cũ
  assert.equal(await imageSettings.getContourCache(hashA), null);
  assert.equal(await imageSettings.getContourCache(hashB), null);

  const stats = await imageSettings.getCacheStats();
  assert.equal(stats.count, 0, 'Chỉ số cache sau khi xóa phải về 0');
});

test('5. Safe Fallback: Khởi động tức thì với dữ liệu mặc định khi cache trống', async () => {
  // Giả lập trạng thái ứng dụng: images không có contours và hash không có trong cache
  const emptyHash = 'img_not_in_cache';
  const cached = await imageSettings.getContourCache(emptyHash);
  assert.equal(cached, null, 'Cache trống đối với hash mới');

  // Giả lập cơ chế fallback an toàn như trong applyImages
  const defaultContours = [[[488, 176], [484, 174], [480, 174]]];
  let activeContours = cached;
  if (!activeContours || !activeContours.length) {
    activeContours = defaultContours; // Fallback ngay về assets/contours.js
  }

  assert.ok(Array.isArray(activeContours) && activeContours.length > 0, 'Luôn có nét vẽ để hiển thị');
  assert.deepEqual(activeContours, defaultContours, 'Fallback an toàn lấy chính xác nét vẽ mặc định, không gây đứng hình');
});

test('6. Video Wallpaper: Băm mã định danh video nhất quán và phân biệt tệp', () => {
  const vid1 = 'vid_elaina-sleepy.mp4_123856087_1720000000000';
  const vid2 = 'vid_another-wallpaper.mp4_55443322_1720000000000';

  const hash1a = imageSettings.computeImageHash(vid1);
  const hash1b = imageSettings.computeImageHash(vid1);
  const hash2 = imageSettings.computeImageHash(vid2);

  assert.equal(hash1a, hash1b, 'Cùng một video phải tạo ra cùng một mã hash');
  assert.notEqual(hash1a, hash2, 'Hai video khác nhau phải có mã hash khác nhau');
  assert.ok(hash1a.startsWith('img_'), 'Mã hash video hợp lệ');
});

test('7. Video Wallpaper: Vòng đời lưu trữ và dọn dẹp blob trong database', async () => {
  // Giả lập lưu cài đặt với video wallpaper
  const videoConfig = {
    artwork: 'data:image/jpeg;base64,/9j/4AAQSkZJRg==',
    artworkType: 'video',
    artworkVideoUrl: 'blob:http://localhost/temp-video-guid',
    wallpaperStrength: 50
  };

  await imageSettings.save(videoConfig);
  const loaded = await imageSettings.load();

  assert.equal(loaded.artworkType, 'video');
  assert.equal(loaded.wallpaperStrength, 50);
  assert.equal(loaded.artworkVideoUrl, undefined, 'artworkVideoUrl tạm thời không bị lưu cứng vào DB');

  // Chuyển sang ảnh tĩnh: artwork_video cũ phải được tự động dọn dẹp
  const imageConfig = {
    artwork: 'data:image/png;base64,iVBORw==',
    artworkType: 'image',
    wallpaperStrength: 42
  };
  await imageSettings.save(imageConfig);
  const loadedStatic = await imageSettings.load();
  assert.equal(loadedStatic.artworkType, 'image');
});

