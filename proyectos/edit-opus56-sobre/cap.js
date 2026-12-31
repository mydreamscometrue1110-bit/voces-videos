const { chromium } = require('playwright');
const fs=require('fs');
const [,, mode, a, b, outdir] = process.argv;   // mode: frames "t1,t2" | range
(async()=>{
  const br=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
  const pg=await br.newPage({viewport:{width:540,height:960},deviceScaleFactor:2});
  pg.on('console',m=>{if(m.type()==='error')console.log('ERR',m.text())});
  pg.on('pageerror',e=>console.log('PAGEERR',e.message));
  await pg.goto('http://127.0.0.1:8765/'+(process.env.PAGE||'mundo.html')+'');
  await pg.waitForFunction(()=>window.cineListo===true,null,{timeout:120000});
  await pg.evaluate(()=>document.fonts.ready);
  fs.mkdirSync(outdir,{recursive:true});
  let ts=[];
  if(mode==='frames') ts=a.split(',').map(Number);
  else { for(let i=parseInt(a);i<parseInt(b);i++) ts.push(i/30); }
  for(const t of ts){
    const t0=Date.now();
    await pg.evaluate(t=>window.renderAt(t),t);
    const name= mode==='frames'? `f_${t.toFixed(2)}.jpg` : `${String(Math.round(t*30)).padStart(5,'0')}.jpg`;
    await pg.screenshot({path:`${outdir}/${name}`,type:'jpeg',quality:93});
    if(mode==='frames') console.log(t, Date.now()-t0,'ms');
  }
  await br.close();
})();
