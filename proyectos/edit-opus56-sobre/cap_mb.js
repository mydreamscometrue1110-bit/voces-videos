// motion blur: 4 subfotogramas por fotograma (obturador de 180°)
const { chromium } = require('playwright');const fs=require('fs');
const [,, a, b, outdir] = process.argv;
(async()=>{
  const br=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
  const pg=await br.newPage({viewport:{width:540,height:960},deviceScaleFactor:2});
  pg.on('pageerror',e=>console.log('PAGEERR',e.message));
  await pg.goto('http://127.0.0.1:8765/'+(process.env.PAGE||'pelea2.html'));
  await pg.waitForFunction(()=>window.cineListo===true,null,{timeout:120000});
  await pg.evaluate(()=>document.fonts.ready);
  fs.mkdirSync(outdir,{recursive:true});
  for(let i=+a;i<+b;i++)for(let k=0;k<4;k++){
    await pg.evaluate(t=>window.renderAt(t),i/30+k/240);
    await pg.screenshot({path:`${outdir}/${String(i).padStart(5,'0')}_${k}.png`});}
  await br.close();})();
