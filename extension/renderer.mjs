// Runtime-only appearance layer. No writes to the installed application.
export function installRenderer(payload, mount) {
  if(window.top!==window)return {installed:false,reason:'child-frame'};
  if(window.__aemeathExtension)return {installed:true,alreadyActive:true};
  let frame=null,watchdog=0,observer=null,priorFocus=null,disposed=false;
  let ready=false,completed=false,phase='loading',wallpaperURL=null,lastImage=null,wallpaperVideo=null,wallpaperVideoBlobURL=null;
  const root=document.documentElement;
  const before=new Map(['--aemeath-wallpaper','--aemeath-wash'].map(key=>[key,[root.style.getPropertyValue(key),root.style.getPropertyPriority(key)]]));
  const originalAttribute=root.getAttribute('data-aemeath-skin');
  const style=document.createElement('style');style.id='aemeath-extension-style';style.textContent=payload.skin;
  function applyIcon(){
    if(!payload.assets?.icon)return;
    let link=document.querySelector('link[rel*="icon"]');
    if(!link){
      link=document.createElement('link');link.rel='icon';link.type='image/png';
      (document.head||document.documentElement).appendChild(link);
    }
    link.href=payload.assets.icon;
  }
  applyIcon();
  function removeOverlay(){
    clearTimeout(watchdog);observer?.disconnect();observer=null;
    frame?.remove();frame=null;
    if(priorFocus?.isConnected)priorFocus.focus();priorFocus=null;
  }
  function dispose(){
    if(disposed)return;disposed=true;removeOverlay();style.remove();
    if(wallpaperURL)URL.revokeObjectURL(wallpaperURL);wallpaperURL=null;lastImage=null;
    if(wallpaperVideoBlobURL){URL.revokeObjectURL(wallpaperVideoBlobURL);wallpaperVideoBlobURL=null;}
    if(wallpaperVideo){wallpaperVideo.pause();wallpaperVideo.remove();wallpaperVideo=null;}
    originalAttribute===null?root.removeAttribute('data-aemeath-skin'):root.setAttribute('data-aemeath-skin',originalAttribute);
    for(const [key,[value,priority]] of before)value?root.style.setProperty(key,value,priority):root.style.removeProperty(key);
    window.removeEventListener('message',message);window.removeEventListener('keydown',keyboard,true);
    delete window.__aemeathExtension;
  }
  function background(data){
    if(!style.isConnected)document.head.appendChild(style);
    const strength=Number.isFinite(data.strength)?Math.max(0,Math.min(75,data.strength)):42;
    const isVideo=(data.artworkType==='video'||data.mediaType==='video'||(data.type==='video'&&data.type!=='aemeath-boot'));

    if(isVideo&&(data.videoBlob||data.videoUrl)&&strength>0){
      // Chế độ VIDEO ĐỘNG: Gỡ bỏ hoàn toàn ảnh nền tĩnh để không bao giờ bị lồng 2 ảnh
      root.style.removeProperty('--aemeath-wallpaper');
      if(wallpaperURL){URL.revokeObjectURL(wallpaperURL);wallpaperURL=null;lastImage=null;}

      if(!wallpaperVideo){
        wallpaperVideo=document.createElement('video');
        wallpaperVideo.id='aemeath-wallpaper-video';
        wallpaperVideo.autoplay=true;wallpaperVideo.loop=true;wallpaperVideo.muted=true;wallpaperVideo.defaultMuted=true;wallpaperVideo.playsInline=true;
        Object.assign(wallpaperVideo.style,{
          position:'fixed',inset:'0',width:'100vw',height:'100vh',objectFit:'cover',
          zIndex:'0',pointerEvents:'none',transition:'opacity .3s ease'
        });
        document.body.prepend(wallpaperVideo);
        document.addEventListener('visibilitychange',()=>{
          if(document.hidden)wallpaperVideo?.pause();
          else if(strength>0)wallpaperVideo?.play().catch(()=>{});
        });
      }

      // Tạo Blob URL trên chính window cha để không bị hủy khi iframe khởi động đóng lại
      if(data.videoBlob && typeof URL!=='undefined' && typeof URL.createObjectURL==='function'){
        if(wallpaperVideoBlobURL)URL.revokeObjectURL(wallpaperVideoBlobURL);
        wallpaperVideoBlobURL=URL.createObjectURL(data.videoBlob);
        wallpaperVideo.src=wallpaperVideoBlobURL;
      } else if(data.videoUrl && wallpaperVideo.src!==data.videoUrl){
        if(wallpaperVideoBlobURL){URL.revokeObjectURL(wallpaperVideoBlobURL);wallpaperVideoBlobURL=null;}
        wallpaperVideo.src=data.videoUrl;
      }
      wallpaperVideo.style.opacity=String(strength/100);
      wallpaperVideo.hidden=false;
      wallpaperVideo.play().catch(()=>{});
    } else {
      // Chế độ ẢNH TĨNH: Tắt và ẩn hoàn toàn video nền
      if(wallpaperVideo){
        wallpaperVideo.pause();
        wallpaperVideo.hidden=true;
        wallpaperVideo.removeAttribute('src');
      }
      if(wallpaperVideoBlobURL){
        URL.revokeObjectURL(wallpaperVideoBlobURL);
        wallpaperVideoBlobURL=null;
      }

      if(typeof data.image==='string'){
        if(/^data:image\/(png|jpeg|webp);base64,/.test(data.image)){
          if(strength>0&&data.image!==lastImage){
            const comma=data.image.indexOf(','),mime=data.image.slice(5,data.image.indexOf(';'));
            const binary=atob(data.image.slice(comma+1)),bytes=new Uint8Array(binary.length);
            for(let i=0;i<binary.length;i++)bytes[i]=binary.charCodeAt(i);
            const previous=wallpaperURL;wallpaperURL=URL.createObjectURL(new Blob([bytes],{type:mime}));lastImage=data.image;
            root.style.setProperty('--aemeath-wallpaper',`url(${JSON.stringify(wallpaperURL)})`);
            if(previous)URL.revokeObjectURL(previous);
          }
        } else if(/^(blob:|https?:|app:)/.test(data.image)){
          if(strength>0){
            root.style.setProperty('--aemeath-wallpaper',`url(${JSON.stringify(data.image)})`);
          }
        }
      }
    }

    if(strength===0){
      root.style.removeProperty('--aemeath-wallpaper');
      if(wallpaperURL)URL.revokeObjectURL(wallpaperURL);wallpaperURL=null;lastImage=null;
      if(wallpaperVideo){wallpaperVideo.pause();wallpaperVideo.hidden=true;wallpaperVideo.removeAttribute('src');}
      if(wallpaperVideoBlobURL){URL.revokeObjectURL(wallpaperVideoBlobURL);wallpaperVideoBlobURL=null;}
    }
    root.style.setProperty('--aemeath-wash',String(1-strength/100));
    root.toggleAttribute('data-aemeath-skin',strength>0);
  }
  function show(settings=false){
    if(disposed||frame)return;
    priorFocus=document.activeElement;phase=settings?'settings':'loading';
    frame=document.createElement('iframe');frame.id='aemeath-extension-overlay';frame.title='启动动画';
    Object.assign(frame.style,{position:'fixed',inset:'0',width:'100%',height:'100%',border:'0',zIndex:'2147483646',background:'transparent',colorScheme:'dark'});
    const current=frame;
    current.addEventListener('load',()=>{
      if(frame!==current||disposed)return;
      try{
        const win=current.contentWindow,doc=win.document;
        // No inline script, eval, network server, or CSP change is needed.
        doc.documentElement.innerHTML=payload.html;
        const css=doc.createElement('style');css.textContent=payload.css;doc.head.appendChild(css);
        win.AEMEATH_EXTERNAL=true;win.AEMEATH_ASSETS=payload.assets;win.AEMEATH_OPEN_SETTINGS=settings;
        // The function is compiled in the parent realm. A closure-bound bridge
        // preserves frame identity without weakening postMessage source checks.
        win.AEMEATH_SEND=data=>message({source:win,data});
        mount(win);current.focus();
      }catch(error){phase='failed';console.error('Aemeath extension:',error.message);removeOverlay();}
    },{once:true});
    current.src='about:blank';document.body.appendChild(current);
    watchdog=setTimeout(()=>{phase='timeout';removeOverlay();},13000);
  }
  function message(event){
    if(!frame||event.source!==frame.contentWindow||event.data?.type!=='aemeath-boot')return;
    const data=event.data;
    if(data.action==='background')background(data);
    if(data.action==='ready'){ready=true;phase='playing';}
    if(data.action==='complete'){completed=true;phase='complete';removeOverlay();}
    if(data.action==='assetError'){phase='failed';removeOverlay();}
    if(data.action==='settings-open'){phase='settings';clearTimeout(watchdog);}
    if(data.action==='settings-close'){phase='playing';watchdog=setTimeout(removeOverlay,13000);}
    if(data.action==='sync-settings'){globalThis.__syncDesktopPet=data.syncDesktopPet;}
    if(data.action==='restore')dispose();
  }
  function keyboard(event){
    if((event.metaKey||event.ctrlKey)&&event.altKey&&event.code==='KeyB'){event.preventDefault();show(true);}
  }
  window.addEventListener('message',message);window.addEventListener('keydown',keyboard,true);
  window.__aemeathExtension={dispose,openSettings:()=>show(true),status:()=>({ready,completed,phase,overlay:!!frame,wallpaper:root.hasAttribute('data-aemeath-skin'),imageBytes:root.style.getPropertyValue('--aemeath-wallpaper').length,syncDesktopPet:globalThis.__syncDesktopPet})};
  if(document.body){applyIcon();show();}
  else{observer=new MutationObserver(()=>{if(document.body){observer.disconnect();observer=null;applyIcon();show();}});observer.observe(document,{childList:true,subtree:true});}
  return {installed:true};
}
