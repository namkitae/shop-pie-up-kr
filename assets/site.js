(function(){
  var d=document,b=d.body;
  // header shadow
  var hd=d.querySelector('.hd');
  function onScroll(){if(hd)hd.classList.toggle('scrolled',scrollY>8)}
  addEventListener('scroll',onScroll,{passive:true});onScroll();
  // drawer
  d.querySelectorAll('[data-open]').forEach(function(x){x.addEventListener('click',function(){b.classList.add('open')})});
  d.querySelectorAll('[data-close]').forEach(function(x){x.addEventListener('click',function(){b.classList.remove('open')})});
  addEventListener('keydown',function(e){if(e.key==='Escape')b.classList.remove('open')});
  // top band close
  var band=d.querySelector('.band');
  try{if(band&&sessionStorage.getItem('bandOff'))band.remove()}catch(e){}
  d.querySelectorAll('[data-band-close]').forEach(function(x){x.addEventListener('click',function(){band.remove();try{sessionStorage.setItem('bandOff','1')}catch(e){}})});
  // rolling search placeholder
  var inp=d.querySelector('.search input');
  if(inp){var words=JSON.parse(inp.getAttribute('data-words')||'[]'),i=0;setInterval(function(){i=(i+1)%words.length;inp.placeholder=words[i]},3200)}
  // hero slider
  var hero=d.querySelector('.hero');
  if(hero){
    var sl=hero.querySelectorAll('.slide'),bar=hero.querySelector('.bar i'),num=hero.querySelector('.num'),cur=0,t,paused=false,pb=hero.querySelector('[data-pause]');
    var reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
    var hv=hero.querySelector('video.hv');if(hv&&reduce){hv.removeAttribute('autoplay');hv.pause()}
    function vid(){if(!hv)return;if(sl[cur].contains(hv)&&!reduce){var pr=hv.play();if(pr&&pr.catch)pr.catch(function(){})}else hv.pause()}
    function go(n){sl[cur].classList.remove('on');cur=(n+sl.length)%sl.length;sl[cur].classList.add('on');vid();num.textContent=('0'+(cur+1)).slice(-2)+' / '+('0'+sl.length).slice(-2);bar.classList.remove('run');void bar.offsetWidth;if(!reduce)bar.classList.add('run');clearTimeout(t);if(!paused&&!reduce)t=setTimeout(function(){go(cur+1)},5500)}
    hero.querySelector('[data-prev]').addEventListener('click',function(){go(cur-1)});
    hero.querySelector('[data-next]').addEventListener('click',function(){go(cur+1)});
    pb.addEventListener('click',function(){paused=!paused;hero.classList.toggle('paused',paused);pb.setAttribute('aria-label',paused?'자동 넘김 재생':'자동 넘김 일시정지');pb.innerHTML=paused?'<svg viewBox="0 0 24 24" width="14" height="14"><path d="M7 5l12 7-12 7z" fill="#111"/></svg>':'<svg viewBox="0 0 24 24" width="14" height="14"><path d="M7 5h3v14H7zM14 5h3v14h-3z" fill="#111"/></svg>';if(!paused)go(cur);else clearTimeout(t)});
    go(0);
  }
  // reveal
  if('IntersectionObserver' in window){var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}})},{rootMargin:'0px 0px -8% 0px'});d.querySelectorAll('.reveal').forEach(function(x){io.observe(x)})}else d.querySelectorAll('.reveal').forEach(function(x){x.classList.add('in')});
  // shop filter
  var shop=d.querySelector('[data-shop]');
  if(shop){
    var cards=[].slice.call(shop.querySelectorAll('.pc')),tabs=d.querySelectorAll('[data-cat]'),cnt=d.querySelector('[data-count]'),sort=d.querySelector('[data-sort]'),empty=d.querySelector('.empty');
    var params=new URLSearchParams(location.search),q=(params.get('q')||'').trim(),cat=(location.hash||'#all').slice(1);
    if(q){var qi=d.querySelector('.search input');if(qi)qi.value=q;d.querySelector('[data-q]').textContent='"'+q+'" 검색 결과 · '}
    function apply(){var n=0;cards.forEach(function(c){var ok=(cat==='all'||c.dataset.c===cat)&&(!q||c.dataset.n.indexOf(q.replace(/\s/g,''))>-1);c.hidden=!ok;if(ok)n++});cnt.textContent=n;tabs.forEach(function(x){x.classList.toggle('on',x.dataset.cat===cat)});empty.hidden=n>0}
    tabs.forEach(function(x){x.addEventListener('click',function(e){e.preventDefault();cat=x.dataset.cat;history.replaceState(null,'',location.pathname+location.search+'#'+cat);apply()})});
    sort.addEventListener('change',function(){var k=sort.value;cards.sort(function(a,b){return k==='low'?a.dataset.p-b.dataset.p:k==='high'?b.dataset.p-a.dataset.p:b.dataset.r-a.dataset.r});cards.forEach(function(c){shop.appendChild(c)})});
    apply();
  }
  // review page filter
  var rf=d.querySelectorAll('[data-rcat]');
  if(rf.length){rf.forEach(function(x){x.addEventListener('click',function(){var c=x.dataset.rcat;rf.forEach(function(y){y.classList.toggle('on',y===x)});d.querySelectorAll('.rvb').forEach(function(blk){blk.hidden=!(c==='all'||blk.dataset.c===c)})})})}
  // detail unfold
  d.querySelectorAll('[data-unfold]').forEach(function(x){x.addEventListener('click',function(){var t=d.getElementById(x.dataset.unfold);t.classList.add('full');x.remove()})});
  // share
  d.querySelectorAll('[data-share]').forEach(function(x){x.addEventListener('click',function(){var u=location.href.split('#')[0];if(navigator.share){navigator.share({title:d.title,url:u}).catch(function(){})}else if(navigator.clipboard){navigator.clipboard.writeText(u).then(function(){x.setAttribute('aria-label','링크가 복사되었습니다');alertless(x)})}})});
  function alertless(x){var s=d.createElement('span');s.textContent='링크 복사됨';s.style.cssText='position:absolute;font-size:12px;background:#111;color:#fff;padding:4px 8px;margin:-34px 0 0 -40px';x.appendChild(s);setTimeout(function(){s.remove()},1500)}
  // top button
  var tb=d.querySelector('[data-top]');if(tb)tb.addEventListener('click',function(){scrollTo({top:0,behavior:'smooth'})});
  // video: pause when reduced motion
  var v=d.querySelector('.film video');if(v&&matchMedia('(prefers-reduced-motion: reduce)').matches){v.removeAttribute('autoplay');v.pause()}
})();
