import { pageTarget, localSocket, connect } from '../extension/cdp.mjs';

const port = 52076;
try {
  const listRes = await fetch(`http://127.0.0.1:${port}/json/list`);
  const list = await listRes.json();
  const target = list.find(pageTarget);

  if (target) {
    const client = await connect(localSocket(target.webSocketDebuggerUrl, port));
    const res = await client.call('Runtime.evaluate', {
      expression: `(() => {
        const root = document.documentElement;
        const style = document.querySelector('#aemeath-extension-style');
        const vid = document.querySelector('#aemeath-wallpaper-video');
        const main = document.querySelector('main');
        const allMains = Array.from(document.querySelectorAll('main')).map(m => ({
          tag: m.tagName,
          id: m.id,
          cls: m.className,
          bg: getComputedStyle(m).backgroundColor,
          w: m.offsetWidth,
          h: m.offsetHeight
        }));
        return {
          dataAemeathSkin: root.hasAttribute('data-aemeath-skin'),
          styleFound: Boolean(style),
          styleLength: style ? style.textContent.length : 0,
          styleSample: style ? style.textContent.slice(0, 300) : null,
          allMains,
          vidFound: Boolean(vid),
          vidSrc: vid ? vid.src : null,
          vidPaused: vid ? vid.paused : null,
          vidOpacity: vid ? getComputedStyle(vid).opacity : null,
          wallpaperVar: root.style.getPropertyValue('--aemeath-wallpaper')
        };
      })()`,
      returnByValue: true
    });
    console.log('ACTIVE STATE:', JSON.stringify(res.result?.value, null, 2));
    client.close();
  }
} catch (e) {
  console.log('Error:', e.message);
}
