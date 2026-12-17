/* Local image import and one-time contour tracing. No network or app privileges. */
(function (scope) {
  'use strict';
  function vectorize(rgba, width, height) {
    const count=width*height, gray=new Float32Array(count), mag=new Float32Array(count), angle=new Uint8Array(count), edge=new Uint8Array(count);
    for(let i=0;i<count;i++)gray[i]=rgba[i*4]*.299+rgba[i*4+1]*.587+rgba[i*4+2]*.114;
    for(let y=1;y<height-1;y++)for(let x=1;x<width-1;x++){
      const i=y*width+x;
      const gx=-gray[i-width-1]+gray[i-width+1]-2*gray[i-1]+2*gray[i+1]-gray[i+width-1]+gray[i+width+1];
      const gy=-gray[i-width-1]-2*gray[i-width]-gray[i-width+1]+gray[i+width-1]+2*gray[i+width]+gray[i+width+1];
      mag[i]=Math.hypot(gx,gy);
      const a=(Math.atan2(gy,gx)*180/Math.PI+180)%180;
      angle[i]=a<22.5||a>=157.5?0:a<67.5?1:a<112.5?2:3;
    }
    const pairs=[[1,-1],[width+1,-width-1],[width,-width],[width-1,-width+1]];
    for(let y=2;y<height-2;y++)for(let x=2;x<width-2;x++){
      const i=y*width+x,[a,b]=pairs[angle[i]];
      if(mag[i]>32&&mag[i]>=mag[i+a]&&mag[i]>mag[i+b])edge[i]=1;
    }
    const neighbors=[-width-1,-width,-width+1,-1,1,width-1,width,width+1];
    const visited=new Uint8Array(count), paths=[];
    function walk(start){
      let current=start,previous=-1;const points=[];
      while(current>=0&&!visited[current]){
        visited[current]=1;points.push([current%width,Math.floor(current/width)]);
        let next=-1,best=-Infinity;
        for(const d of neighbors){const n=current+d;if(n<0||n>=count||!edge[n]||visited[n])continue;
          const dx=n%width-current%width,dy=Math.floor(n/width)-Math.floor(current/width);
          const score=previous<0?mag[n]:dx*(current%width-previous%width)+dy*(Math.floor(current/width)-Math.floor(previous/width));
          if(score>best){best=score;next=n;}
        }
        previous=current;current=next;
      }
      if(points.length>=8)paths.push(points.filter((_,i)=>i%2===0||i===points.length-1).map(([x,y])=>[Math.round(x*1536/width),Math.round(y*1024/height)]));
    }
    // Start at endpoints first, then trace the remaining closed loops.
    for(let i=0;i<count;i++)if(edge[i]&&!visited[i]&&neighbors.reduce((n,d)=>n+(edge[i+d]||0),0)<=1)walk(i);
    for(let i=0;i<count;i++)if(edge[i]&&!visited[i])walk(i);
    return paths.sort((a,b)=>b.length-a.length).slice(0,1200);
  }
  function computeImageHash(str) {
    if (typeof str !== 'string' || !str) return 'img_00000000000000';
    let h1 = 0xdeadbeef ^ 0, h2 = 0x41c6ce57 ^ 0;
    const len = str.length;
    const step = len > 32768 ? Math.floor(len / 8192) : 1;
    for (let i = 0; i < len; i += step) {
      const ch = str.charCodeAt(i);
      h1 = Math.imul(h1 ^ ch, 2654435761);
      h2 = Math.imul(h2 ^ ch, 1597334677);
    }
    h1 = Math.imul(h1 ^ len, 2246822507);
    h2 = Math.imul(h2 ^ (len >>> 16), 3266489909);
    h1 ^= Math.imul(h2 ^ (h2 >>> 13), 3266489909);
    h2 ^= Math.imul(h1 ^ (h1 >>> 13), 2246822507);
    return 'img_' + (4294967296 * (2097151 & h2) + (h1 >>> 0)).toString(16).padStart(14, '0');
  }

  const memoryStore = new Map();

  async function database(action, key, value) {
    const targetKey = key || 'images';
    if (typeof indexedDB === 'undefined') {
      if (action === 'read') return memoryStore.get(targetKey) || (targetKey === 'images' ? {} : null);
      if (action === 'write') { memoryStore.set(targetKey, value); return value; }
      if (action === 'delete') { memoryStore.delete(targetKey); return true; }
      if (action === 'clear_contours') {
        for (const k of Array.from(memoryStore.keys())) {
          if (k.startsWith('contour_') || k === 'contour_index') memoryStore.delete(k);
        }
        return true;
      }
      return null;
    }

    return new Promise((resolve, reject) => {
      const open = indexedDB.open('aemeath-startup-images', 1);
      open.onupgradeneeded = () => open.result.createObjectStore('settings');
      open.onerror = () => reject(open.error);
      open.onsuccess = () => {
        const db = open.result;
        const txMode = action === 'read' ? 'readonly' : 'readwrite';
        const tx = db.transaction('settings', txMode);
        const store = tx.objectStore('settings');
        let request;

        if (action === 'read') {
          request = store.get(targetKey);
        } else if (action === 'write') {
          request = store.put(value, targetKey);
        } else if (action === 'delete') {
          request = store.delete(targetKey);
        } else if (action === 'clear_contours') {
          const indexReq = store.get('contour_index');
          indexReq.onsuccess = () => {
            const index = indexReq.result;
            if (Array.isArray(index)) {
              for (const h of index) store.delete('contour_' + h);
            }
            store.delete('contour_index');
          };
          if (typeof store.getAllKeys === 'function') {
            const allReq = store.getAllKeys();
            allReq.onsuccess = () => {
              const allKeys = allReq.result || [];
              for (const k of allKeys) {
                if (typeof k === 'string' && (k.startsWith('contour_') || k === 'contour_index')) {
                  store.delete(k);
                }
              }
            };
          }
        }

        tx.oncomplete = () => {
          db.close();
          if (action === 'read') {
            resolve(request.result || (targetKey === 'images' ? {} : null));
          } else {
            resolve(value);
          }
        };
        tx.onerror = tx.onabort = () => {
          db.close();
          reject(tx.error || new Error('Lỗi truy xuất cơ sở dữ liệu'));
        };
      };
    });
  }

  async function getContourCache(hash) {
    if (!hash) return null;
    try {
      const cached = await database('read', 'contour_' + hash);
      if (cached && Array.isArray(cached.contours) && cached.contours.length > 0) {
        return cached.contours;
      }
      if (Array.isArray(cached) && cached.length > 0) {
        return cached;
      }
    } catch {}
    return null;
  }

  async function saveContourCache(hash, contours) {
    if (!hash || !Array.isArray(contours) || !contours.length) return false;
    try {
      const record = {
        hash,
        contours,
        count: contours.length,
        createdAt: Date.now()
      };
      await database('write', 'contour_' + hash, record);

      const currentIndex = (await database('read', 'contour_index')) || [];
      const indexArr = Array.isArray(currentIndex) ? currentIndex : [];
      if (!indexArr.includes(hash)) {
        indexArr.push(hash);
        if (indexArr.length > 30) {
          const removed = indexArr.shift();
          try { await database('delete', 'contour_' + removed); } catch {}
        }
        await database('write', 'contour_index', indexArr);
      }
      return true;
    } catch (err) {
      console.warn('Lỗi ghi cache nét vẽ:', err);
      return false;
    }
  }

  async function clearContourCache() {
    try {
      await database('clear_contours');
      return { cleared: true };
    } catch (err) {
      console.warn('Lỗi xóa cache nét vẽ:', err);
      return { cleared: false, error: err.message };
    }
  }

  async function getCacheStats() {
    try {
      const index = (await database('read', 'contour_index')) || [];
      return { count: Array.isArray(index) ? index.length : 0 };
    } catch {
      return { count: 0 };
    }
  }

  async function importImage(file, kind) {
    if (kind === 'avatar') {
      if (file.size > 30 * 1024 * 1024) throw new Error('Vui lòng chọn ảnh đại diện nhỏ hơn 30 MB.');
      if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type)) throw new Error('Vui lòng chọn định dạng ảnh PNG, JPEG hoặc WebP.');
      const url = URL.createObjectURL(file), img = new Image();
      try {
        img.src = url;
        await img.decode();
        const canvas = document.createElement('canvas');
        canvas.width = 512; canvas.height = 512;
        const ctx = canvas.getContext('2d');
        ctx.fillStyle = '#08060d'; ctx.fillRect(0, 0, 512, 512);
        const scale = Math.max(512 / img.naturalWidth, 512 / img.naturalHeight);
        const w = img.naturalWidth * scale, h = img.naturalHeight * scale;
        ctx.drawImage(img, (512 - w) / 2, (512 - h) / 2, w, h);
        return { avatar: canvas.toDataURL('image/png') };
      } finally {
        URL.revokeObjectURL(url);
      }
    }

    // Xử lý Hình nền (Artwork): Hỗ trợ cả Hình ảnh tĩnh (PNG/JPEG/WebP) và Video động (MP4/WebM/OGG/MOV)
    const isVideo = (file.type && file.type.startsWith('video/')) || /\.(mp4|webm|ogg|mov)$/i.test(file.name || '');
    if (isVideo) {
      if (file.size > 250 * 1024 * 1024) throw new Error('Vui lòng chọn tệp video nhỏ hơn 250 MB.');
      const videoUrl = URL.createObjectURL(file);
      const video = document.createElement('video');
      video.muted = true; video.playsInline = true; video.preload = 'auto';
      video.src = videoUrl;

      try {
        await new Promise((resolve, reject) => {
          const timer = setTimeout(() => reject(new Error('Giải mã video quá thời gian (timeout).')), 15000);
          const onReady = () => {
            if (video.videoWidth > 0 && video.readyState >= 2) {
              clearTimeout(timer);
              resolve();
            }
          };
          if (video.readyState >= 2 && video.videoWidth > 0) {
            clearTimeout(timer);
            resolve();
          } else {
            video.onloadeddata = onReady;
            video.oncanplay = onReady;
          }
          video.onerror = () => {
            clearTimeout(timer);
            reject(new Error('Trình duyệt không thể giải mã định dạng video này: ' + (video.error ? video.error.message : '')));
          };
        });

        const canvas = document.createElement('canvas');
        canvas.width = 1536; canvas.height = 1024;
        const ctx = canvas.getContext('2d');
        ctx.fillStyle = '#08060d'; ctx.fillRect(0, 0, 1536, 1024);
        const vw = video.videoWidth || 1536, vh = video.videoHeight || 1024;
        const scale = Math.max(1536 / vw, 1024 / vh);
        const w = vw * scale, h = vh * scale;
        ctx.drawImage(video, (1536 - w) / 2, (1024 - h) / 2, w, h);
        const poster = canvas.toDataURL('image/jpeg', 0.90);

        // Tính mã băm định danh video siêu nhanh dựa trên thông tin tệp + poster
        const videoId = `vid_${file.name}_${file.size}_${file.lastModified || 0}`;
        const hash = computeImageHash(videoId + poster.slice(0, 3000));

        // Lưu tệp video (Blob nhị phân nguyên gốc) vào IndexedDB
        await database('write', 'artwork_video', file);

        // Kiểm tra xem nét vẽ Frame 0 của video này đã có trong Cache chưa
        const cached = await getContourCache(hash);
        if (cached && Array.isArray(cached) && cached.length > 0) {
          return {
            artwork: poster,
            artworkType: 'video',
            artworkVideoUrl: videoUrl,
            artworkVideoBlob: file,
            artworkVideoHash: hash,
            contours: cached,
            contourHash: hash,
            fromCache: true
          };
        }

        // Nếu chưa có: Pre-compute trích xuất nét vẽ từ Frame 0
        const small = document.createElement('canvas');
        small.width = 768; small.height = 512;
        const smallCtx = small.getContext('2d', { willReadFrequently: true });
        smallCtx.drawImage(canvas, 0, 0, 768, 512);
        const contours = vectorize(smallCtx.getImageData(0, 0, 768, 512).data, 768, 512);
        if (!contours.length) throw new Error('Đường nét của khung hình đầu video quá mờ, vui lòng chọn video có chi tiết rõ ràng hơn.');

        await saveContourCache(hash, contours);

        return {
          artwork: poster,
          artworkType: 'video',
          artworkVideoUrl: videoUrl,
          artworkVideoBlob: file,
          artworkVideoHash: hash,
          contours,
          contourHash: hash,
          fromCache: false
        };
      } catch (error) {
        URL.revokeObjectURL(videoUrl);
        throw new Error(error.message || 'Không thể xử lý tệp video này.');
      }
    }

    // Trường hợp hình ảnh tĩnh
    if (file.size > 30 * 1024 * 1024) throw new Error('Vui lòng chọn hình ảnh nhỏ hơn 30 MB.');
    if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type)) throw new Error('Vui lòng chọn định dạng ảnh PNG, JPEG, WebP hoặc video MP4, WebM.');
    const url = URL.createObjectURL(file), img = new Image();
    try {
      img.src = url;
      await img.decode();
      const canvas = document.createElement('canvas');
      canvas.width = 1536; canvas.height = 1024;
      const ctx = canvas.getContext('2d');
      ctx.fillStyle = '#08060d';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      const scale = Math.max(canvas.width / img.naturalWidth, canvas.height / img.naturalHeight);
      const w = img.naturalWidth * scale, h = img.naturalHeight * scale;
      ctx.drawImage(img, (canvas.width - w) / 2, (canvas.height - h) / 2, w, h);
      const image = canvas.toDataURL('image/png');

      // Tự động xóa video cũ trong database khi người dùng đổi sang ảnh tĩnh
      try { await database('delete', 'artwork_video'); } catch {}

      const hash = computeImageHash(image);
      const cached = await getContourCache(hash);
      if (cached && Array.isArray(cached) && cached.length > 0) {
        return { artwork: image, artworkType: 'image', contours: cached, contourHash: hash, fromCache: true };
      }

      const small = document.createElement('canvas');
      small.width = 768; small.height = 512;
      const smallCtx = small.getContext('2d', { willReadFrequently: true });
      smallCtx.drawImage(canvas, 0, 0, 768, 512);
      const contours = vectorize(smallCtx.getImageData(0, 0, 768, 512).data, 768, 512);
      if (!contours.length) throw new Error('Đường nét của hình ảnh quá mờ, vui lòng chọn hình có độ tương phản và viền rõ hơn.');

      await saveContourCache(hash, contours);

      return { artwork: image, artworkType: 'image', contours, contourHash: hash, fromCache: false };
    } catch (error) {
      throw new Error(error.message || 'Hình ảnh không thể đọc được, vui lòng đổi hình khác.');
    } finally {
      URL.revokeObjectURL(url);
    }
  }

  function extractContours(img) {
    const canvas = document.createElement('canvas');
    canvas.width = 768; canvas.height = 512;
    const ctx = canvas.getContext('2d', { willReadFrequently: true });
    ctx.fillStyle = '#08060d'; ctx.fillRect(0, 0, 768, 512);
    const nw = img.naturalWidth || img.videoWidth || img.width || 768;
    const nh = img.naturalHeight || img.videoHeight || img.height || 512;
    const scale = Math.max(768 / nw, 512 / nh), w = nw * scale, h = nh * scale;
    ctx.drawImage(img, (768 - w) / 2, (512 - h) / 2, w, h);
    return vectorize(ctx.getImageData(0, 0, 768, 512).data, 768, 512);
  }

  async function loadImages() {
    const images = (await database('read', 'images')) || {};
    if (images.artworkType === 'video') {
      try {
        const videoBlob = await database('read', 'artwork_video');
        if (videoBlob && typeof URL !== 'undefined' && typeof URL.createObjectURL === 'function') {
          images.artworkVideoBlob = videoBlob;
          images.artworkVideoUrl = URL.createObjectURL(videoBlob);
        }
      } catch (e) {
        console.warn('Lỗi đọc video background từ IndexedDB:', e);
      }
    }
    return images;
  }

  async function saveImages(images) {
    const clean = { ...images };
    delete clean.artworkVideoUrl; // URL blob cục bộ chỉ sống trong phiên, không lưu vào JSON/IndexedDB
    delete clean.artworkVideoBlob;
    if (clean.artworkType !== 'video') {
      try { await database('delete', 'artwork_video'); } catch {}
    }
    return database('write', 'images', clean);
  }

  const api = {
    load: loadImages,
    save: saveImages,
    getVideoBlob: () => database('read', 'artwork_video'),
    computeImageHash,
    getContourCache,
    saveContourCache,
    clearContourCache,
    getCacheStats,
    importImage,
    extractContours,
    vectorize
  };

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = api;
  }
  scope.imageSettings = api;
})(typeof window === 'undefined' ? {} : window);
