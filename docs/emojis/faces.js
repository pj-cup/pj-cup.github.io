// The face parts, the crew and guest faces, and render(face) -> SVG string. Hand-written (not generated).
// Loaded as a plain script by the emoji maker (./index.html) and the session card maker (../book/index.html),
// and run in headless Chrome by render_emojis.py. No DOM access here.
const Faces=(()=>{
const ink='#2b1d16',D='#5a1f22',HEX=/^#[0-9a-f]{6}$/i;
const shade=(h,f)=>{const n=parseInt(h.slice(1),16);return '#'+[(n>>16)&255,(n>>8)&255,n&255].map(v=>Math.min(255,Math.round(v*f)).toString(16).padStart(2,'0')).join('')};
const M=p=>p+`<g transform="matrix(-1 0 0 1 200 0)">${p}</g>`;
const st=(d,c,w=5)=>`<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
const base=(c,o=1)=>`<path d="M30 102 Q28 32 100 32 Q172 32 170 102 Q156 62 100 60 Q44 62 30 102Z" fill="${c}" opacity="${o}"/>`;
const ring=(cx,cy,R,r,c,from,to,step)=>{let o='';for(let a=from;a<=to;a+=step){const t=a*Math.PI/180;o+=`<circle cx="${(cx+R*Math.cos(t)).toFixed(1)}" cy="${(cy+R*Math.sin(t)).toFixed(1)}" r="${r}" fill="${c}"/>`}return o};
const mus=c=>`<path d="M78 136 Q90 124 100 131 Q110 124 122 136 Q110 139 100 135 Q90 139 78 136Z" fill="${c}"/>`;

const SKIN=[['#ffdbac','Light'],['#f1c27d','Medium-light'],['#e0ac69','Medium'],['#c68642','Medium-dark'],['#8d5524','Dark'],['#5c3a21','Deep'],['#ffcc33','Classic yellow'],['#fde7d6','Fair'],['#c9a274','Olive'],['#3d2314','Ebony'],['#9fd36a','Alien green'],['#8fb8ff','Sky blue'],['#c48a64','Tan']];
const HC=[['#1d1a19','Black'],['#4a2e1e','Dark brown'],['#8a5631','Brown'],['#e2b75c','Blonde'],['#b5452b','Red'],['#bdb8b0','Gray'],['#f2f0ea','White'],['#e86aa6','Pink'],['#3f6fd8','Blue'],['#7c2f1a','Auburn'],['#ff8a3d','Orange'],['#7a3fbf','Purple'],['#2fb38a','Teal'],['#cddc24','Neon'],['#c45a0a','Copper']];
const EC=[['#5a3a22','Brown'],['#2f6fb0','Blue'],['#3c8a4f','Green'],['#8a6d3b','Hazel'],['#6b6f78','Gray'],['#1d1a19','Black'],['#8a4fbf','Violet'],['#b8862b','Amber'],['#c0293b','Red']];

const HAIR={
  bald:['Bald',()=>['','']],
  buzz:['Buzz',c=>['',base(c,.55)]],
  short:['Short',c=>['',`<path d="M30 104 Q26 28 100 28 Q174 28 170 104 Q162 66 132 56 Q116 68 100 60 Q84 68 68 56 Q38 66 30 104Z" fill="${c}"/>`]],
  crop:['Crop',c=>['',`<path d="M32 96 Q30 34 100 32 Q170 34 168 96 Q160 66 140 58 Q120 52 104 56 L100 50 Q70 50 52 62 Q38 72 32 96Z" fill="${c}"/>`+`<path d="M100 38 L102 52" fill="none" stroke="#fff" stroke-width="3" opacity=".2" stroke-linecap="round"/>`]],
  neat:['Side part',c=>['',`<path d="M30 100 Q28 30 100 30 Q172 30 170 100 Q166 68 150 58 L120 54 Q96 52 72 58 Q42 64 30 100Z" fill="${c}"/>`+`<path d="M70 36 Q72 48 76 56" fill="none" stroke="#fff" stroke-width="3" opacity=".2" stroke-linecap="round"/>`+`<path d="M90 40 Q120 34 150 46" fill="none" stroke="#fff" stroke-width="3" opacity=".2" stroke-linecap="round"/>`]],
  textured:['Textured',c=>['',`<path d="M30 98 Q26 52 44 44 L46 30 L58 38 L64 20 L76 32 L86 16 L96 30 L108 14 L116 30 L128 18 L134 34 L146 26 L150 42 Q174 52 170 98 Q160 66 130 60 Q100 56 70 60 Q40 66 30 98Z" fill="${c}" stroke="${c}" stroke-width="5" stroke-linejoin="round"/>`]],
  bangs:['Bangs',c=>['',`<path d="M28 104 Q20 28 100 26 Q180 28 172 104 Q168 86 162 78 Q140 72 100 72 Q60 72 38 78 Q32 86 28 104Z" fill="${c}"/>`+`<path d="M64 46 Q100 34 136 46" fill="none" stroke="#fff" stroke-width="3" opacity=".2" stroke-linecap="round"/>`]],
  curtain:['Curtain',c=>['',`<path d="M28 106 Q20 28 100 24 Q180 28 172 106 Q168 82 150 70 Q122 58 104 74 L100 60 L96 74 Q78 58 50 70 Q32 82 28 106Z" fill="${c}"/>`]],
  undercut:['Undercut',c=>['',base(c,.4)+`<path d="M42 72 Q38 24 100 20 Q162 24 158 72 Q132 54 100 56 Q68 54 42 72Z" fill="${c}"/>`]],
  spiky:['Spiky',c=>['',`<path d="M30 100 L34 52 L50 62 L56 30 L76 48 L90 16 L104 44 L122 18 L132 48 L148 32 L152 62 L168 54 L170 100 Q154 62 100 60 Q46 62 30 100Z" fill="${c}" stroke="${c}" stroke-width="2" stroke-linejoin="round"/>`]],
  curly:['Curly',c=>['',base(c)+ring(100,103,66,17,c,190,350,16)]],
  afro:['Afro',c=>[`<circle cx="100" cy="90" r="76" fill="${c}"/>`+ring(100,90,74,15,c,0,330,30),base(c)]],
  locs:['Locs',c=>{const L=[[24,176],[38,168],[52,150],[148,150],[162,168],[176,176]];return[`<circle cx="100" cy="96" r="72" fill="${c}"/>`+L.map(([x,y])=>`<rect x="${x-7}" y="70" width="14" height="${y-70}" rx="7" fill="${c}"/>`).join(''),base(c)]}],
  long:['Long',c=>[`<path d="M28 110 Q20 26 100 26 Q180 26 172 110 L176 186 Q150 196 140 168 L60 168 Q50 196 24 186Z" fill="${c}"/>`,`<path d="M30 106 Q26 30 100 30 Q172 30 170 104 Q156 54 98 58 Q66 78 30 106Z" fill="${c}"/>`]],
  bun:['Bun',c=>[`<circle cx="100" cy="30" r="24" fill="${c}"/>`,base(c)]],
  mohawk:['Mohawk',c=>['',base(c,.35)+`<path d="M86 62 Q82 14 100 4 Q118 14 114 62 Q100 56 86 62Z" fill="${c}"/>`]],
  messy:['Messy',c=>['',`<path d="M28 104 Q12 52 38 34 Q40 16 60 20 Q70 4 90 14 Q104 2 120 14 Q140 6 150 24 Q170 24 166 44 Q186 64 172 104 Q166 70 150 62 Q100 50 50 62 Q34 72 28 104Z" fill="${c}" stroke="${c}" stroke-width="2" stroke-linejoin="round"/>`]],
  parted:['Long parted',c=>[`<path d="M28 110 Q20 26 100 26 Q180 26 172 110 L176 186 Q150 196 140 168 L60 168 Q50 196 24 186Z" fill="${c}"/>`,`<path d="M30 110 Q24 28 100 26 Q176 28 170 110 Q164 60 106 44 L100 38 L94 44 Q36 60 30 110Z" fill="${c}"/>`]],
  ombre:['Long ombré',c=>[`<path d="M28 110 Q20 26 100 26 Q180 26 172 110 L176 186 Q150 196 140 168 L60 168 Q50 196 24 186Z" fill="${c}"/><path d="M25 150 L24 186 Q50 196 60 168 L58 150Z M175 150 L176 186 Q150 196 140 168 L142 150Z" fill="#d8ad74"/>`,`<path d="M30 110 Q24 28 100 26 Q176 28 170 110 Q164 60 106 44 L100 38 L94 44 Q36 60 30 110Z" fill="${c}"/>`]],
  fringe:['Side fringe',c=>['',`<path d="M28 110 Q16 28 100 22 Q184 28 172 106 Q168 82 160 72 Q134 60 112 64 Q82 70 64 88 Q50 96 42 114 Q34 110 28 110Z" fill="${c}"/><path d="M76 40 Q110 30 146 42" fill="none" stroke="#fff" stroke-width="3" opacity=".15" stroke-linecap="round"/>`]],
  swept:['Swept up',c=>['',`<path d="M31 102 Q22 30 94 20 Q154 12 168 58 Q173 80 170 102 Q164 72 150 62 Q124 50 98 56 Q62 58 46 74 Q36 86 31 102Z" fill="${c}"/><path d="M70 40 Q100 28 140 34" fill="none" stroke="#fff" stroke-width="3" opacity=".18" stroke-linecap="round"/>`]],
  shaggy:['Shaggy',c=>['',`<path d="M28 108 Q20 26 100 24 Q180 26 172 108 Q168 84 158 70 L150 88 L140 66 L126 86 L116 64 L102 84 L90 64 L78 86 L66 66 L54 88 L46 70 Q34 84 28 108Z" fill="${c}" stroke="${c}" stroke-width="2" stroke-linejoin="round"/>`]],
  ponytail:['Ponytail',c=>[`<path d="M150 50 Q194 58 186 120 Q182 150 166 162 Q172 128 156 96Z" fill="${c}"/>`,`<path d="M30 102 Q26 28 100 28 Q174 28 170 102 Q160 60 100 56 Q42 60 30 102Z" fill="${c}"/><circle cx="158" cy="58" r="6" fill="#e2483d"/>`]],
  pigtails:['Pigtails',c=>[`<circle cx="26" cy="74" r="22" fill="${c}"/><circle cx="174" cy="74" r="22" fill="${c}"/>`,base(c)+`<circle cx="42" cy="68" r="5" fill="#e86aa6"/><circle cx="158" cy="68" r="5" fill="#e86aa6"/>`]],
  slick:['Slicked back',c=>['',`<path d="M32 94 Q30 26 100 24 Q170 26 168 94 Q162 54 100 48 Q38 54 32 94Z" fill="${c}"/><path d="M64 44 Q100 30 140 40 M70 52 Q100 40 134 48" fill="none" stroke="#fff" stroke-width="3" opacity=".2" stroke-linecap="round"/>`]],
  flattop:['Flat top',c=>['',`<path d="M32 100 L34 34 Q34 20 50 20 H150 Q166 20 166 34 L168 100 Q156 64 100 62 Q44 64 32 100Z" fill="${c}"/>`]],
  quiff:['Quiff',c=>['',`<path d="M30 100 Q28 40 66 34 Q76 4 118 6 Q152 10 150 36 Q172 48 170 100 Q160 66 130 58 Q100 54 70 58 Q40 66 30 100Z" fill="${c}"/><path d="M84 18 Q110 8 136 22" fill="none" stroke="#fff" stroke-width="3" opacity=".2" stroke-linecap="round"/>`]],
  cornrows:['Cornrows',c=>['',base(c)+[64,82,100,118,136].map(x=>`<path d="M${x} 36 Q${x+(x-100)*.25} 48 ${x+(x-100)*.5} 62" fill="none" stroke="#000" stroke-opacity=".28" stroke-width="3" stroke-linecap="round"/>`).join('')]],
  topknot:['Top knot',c=>[`<circle cx="100" cy="22" r="17" fill="${c}"/>`,`<path d="M34 92 Q30 30 100 28 Q170 30 166 92 Q156 56 100 54 Q44 56 34 92Z" fill="${c}"/><rect x="88" y="32" width="24" height="6" rx="3" fill="#e2483d"/>`]],
  bob:['Bob',c=>[`<path d="M22 108 Q16 24 100 22 Q184 24 178 108 L180 152 Q162 164 146 152 L54 152 Q38 164 20 152Z" fill="${c}"/>`,`<path d="M28 104 Q20 28 100 26 Q180 28 172 104 Q168 86 162 78 Q140 72 100 72 Q60 72 38 78 Q32 86 28 104Z" fill="${c}"/>`]],
  wavy:['Long wavy',c=>[`<path d="M28 110 Q20 26 100 26 Q180 26 172 110 Q184 130 172 150 Q184 168 168 184 Q150 192 144 170 L56 170 Q50 192 32 184 Q16 168 28 150 Q16 130 28 110Z" fill="${c}"/>`,`<path d="M30 106 Q26 30 100 30 Q172 30 170 104 Q156 54 98 58 Q66 78 30 106Z" fill="${c}"/>`]],
  messybob:['Messy bob',c=>[`<path d="M20 108 Q14 22 100 20 Q186 22 180 108 L184 146 L174 140 L176 158 L162 148 L158 160 L146 150 L54 150 L42 160 L38 148 L24 158 L26 140 L16 146Z" fill="${c}" stroke="${c}" stroke-width="2" stroke-linejoin="round"/>`,`<path d="M26 108 Q16 26 100 22 Q184 26 174 108 Q172 92 166 82 Q162 90 158 98 Q154 80 146 72 Q142 82 136 90 Q130 76 124 68 Q118 78 110 84 Q106 72 98 64 Q90 74 84 78 Q82 70 74 64 Q66 74 60 86 Q56 76 50 72 Q44 84 40 94 Q32 98 26 108Z" fill="${c}" stroke="${c}" stroke-width="2" stroke-linejoin="round"/><path d="M70 32 Q90 40 94 66 M128 30 Q142 44 136 64 M46 50 Q38 70 36 96" fill="none" stroke="#fff" stroke-width="2" opacity=".35" stroke-linecap="round"/>`]],
  swoop:['Swoop bob',c=>[`<path d="M24 110 Q18 28 100 26 Q182 28 176 110 Q178 136 188 148 Q174 162 156 150 L44 150 Q26 162 12 148 Q22 136 24 110Z" fill="${c}"/>`,`<path d="M100 28 Q36 26 28 108 Q26 120 32 130 Q36 98 52 82 Q80 66 100 40 Q122 68 150 86 Q166 100 168 130 Q174 120 172 108 Q164 26 100 28Z" fill="${c}"/><path d="M118 42 Q128 37 138 42" fill="none" stroke="#fff" stroke-width="4" opacity=".75" stroke-linecap="round"/><circle cx="109" cy="44" r="2.6" fill="#fff" opacity=".75"/>`]],
  sleekbob:['Sleek bob',c=>[`<path d="M24 108 Q18 26 100 24 Q182 26 176 108 L178 148 Q178 166 158 164 L42 164 Q22 166 22 148Z" fill="${c}"/><path d="M22 136 L22 148 Q22 166 42 164 L60 164 L60 136Z M178 136 L178 148 Q178 166 158 164 L140 164 L140 136Z" fill="#c08a5a" opacity=".35"/>`,`<path d="M100 28 Q34 28 28 110 L28 150 Q34 166 48 156 Q40 112 50 82 Q70 50 100 38 Q130 50 150 82 Q160 112 152 156 Q166 166 172 150 L172 110 Q166 28 100 28Z" fill="${c}"/><path d="M28 136 L28 150 Q34 166 48 156 Q44 146 43 136Z M172 136 L172 150 Q166 166 152 156 Q156 146 157 136Z" fill="#c08a5a" opacity=".35"/><path d="M100 30 L100 40" stroke="#fff" stroke-width="2.5" opacity=".35" stroke-linecap="round"/><path d="M60 46 Q76 36 92 34 M140 46 Q124 36 108 34" fill="none" stroke="#fff" stroke-width="3" opacity=".18" stroke-linecap="round"/>`]],
  braids:['Braids',c=>[[26,174].map(x=>[0,1,2,3,4].map(i=>`<ellipse cx="${x}" cy="${112+i*15}" rx="11" ry="9" fill="${c}"/>`).join('')+`<circle cx="${x}" cy="186" r="5" fill="#e86aa6"/>`).join(''),`<path d="M30 110 Q24 28 100 26 Q176 28 170 110 Q164 60 106 44 L100 38 L94 44 Q36 60 30 110Z" fill="${c}"/>`]],
  tousled:['Wavy medium',c=>[`<path d="M26 110 Q10 70 30 46 Q36 22 66 20 Q84 6 104 14 Q130 6 148 22 Q176 28 174 56 Q190 80 174 110 Q188 124 180 138 Q190 154 174 164 Q162 172 154 158 L46 158 Q38 172 26 164 Q10 154 20 138 Q12 124 26 110Z" fill="${c}"/>`,`<path d="M28 112 Q18 30 96 22 Q178 22 172 112 Q168 94 160 84 Q158 70 144 62 Q130 54 114 58 Q98 58 86 62 Q72 66 60 62 Q46 66 40 82 Q32 96 28 112Z" fill="${c}"/><path d="M66 32 Q54 6 86 4 Q74 14 94 26Z" fill="${c}"/><path d="M60 40 Q78 30 98 34 M118 34 Q140 34 152 50 M40 70 Q44 56 54 50" fill="none" stroke="#fff" stroke-width="3" opacity=".3" stroke-linecap="round"/>`]],
};
const dot=x=>`<ellipse cx="${x}" cy="98" rx="7" ry="9" fill="${ink}"/><circle cx="${x+2.5}" cy="94.5" r="2.2" fill="#fff"/>`;
const arc=x=>st(`M${x-11} 101 Q${x} 88 ${x+11} 101`,ink,5);
const starP=(cx,cy,R,r)=>Array.from({length:10},(_,i)=>{const a=(i*36-90)*Math.PI/180,d=i%2?r:R;return (cx+d*Math.cos(a)).toFixed(1)+' '+(cy+d*Math.sin(a)).toFixed(1)}).join(' ');
const bigEye=(x,e)=>`<ellipse cx="${x}" cy="98" rx="13" ry="14" fill="#fff" stroke="${ink}" stroke-width="2.5"/><circle cx="${x}" cy="100" r="8" fill="${e}"/><circle cx="${x}" cy="100" r="4" fill="${ink}"/><circle cx="${x+3}" cy="96" r="2.6" fill="#fff"/>`;
const EYES={
  dot:['Dots',()=>dot(72)+dot(128)],
  big:['Big',e=>bigEye(72,e)+bigEye(128,e)],
  happy:['Happy',()=>arc(72)+arc(128)],
  sleepy:['Sleepy',()=>M(st('M60 97 Q72 105 84 97',ink,5)+st('M63 101 L59 106',ink,3))],
  narrow:['Narrow',()=>[72,128].map(x=>`<path d="M${x-10} 99 Q${x} 91 ${x+10} 98 Q${x} 104 ${x-10} 99Z" fill="${ink}"/><circle cx="${x+2}" cy="97" r="1.6" fill="#fff"/>`).join('')],
  wink:['Wink',()=>dot(72)+arc(128)],
  hearts:['Hearts',()=>[72,128].map(x=>`<path d="M${x} 108 C${x-15} 97 ${x-9} 84 ${x} 92 C${x+9} 84 ${x+15} 97 ${x} 108Z" fill="#e8344e"/>`).join('')],
  stars:['Stars',()=>[72,128].map(x=>`<polygon points="${starP(x,98,14,6)}" fill="#ffc928" stroke="${ink}" stroke-width="2" stroke-linejoin="round"/>`).join('')],
  teary:['Teary',()=>dot(72)+dot(128)+M(`<path d="M66 108 Q59 120 66 125 Q73 120 66 108Z" fill="#5bc0f0" stroke="#2a8bc0" stroke-width="1.5"/>`)],
  side:['Side-eye',()=>[72,128].map(x=>`<ellipse cx="${x}" cy="98" rx="12" ry="9" fill="#fff" stroke="${ink}" stroke-width="2.5"/><circle cx="${x+6}" cy="99" r="5" fill="${ink}"/>`).join('')],
  dizzy:['Dizzy',()=>[72,128].map(x=>st(`M${x-8} 90 L${x+8} 106 M${x+8} 90 L${x-8} 106`,ink,5)).join('')],
  lashes:['Lashes',()=>[72,128].map(x=>dot(x)+st(`M${x-8} 89 L${x-12} 83 M${x} 87 L${x} 80 M${x+8} 89 L${x+12} 83`,ink,2.5)).join('')],
  sparkle:['Sparkle',()=>[72,128].map(x=>`<ellipse cx="${x}" cy="98" rx="9" ry="12" fill="${ink}"/><circle cx="${x+3}" cy="93" r="3.5" fill="#fff"/><circle cx="${x-3}" cy="104" r="1.8" fill="#fff"/>`).join('')],
  wide:['Wide',()=>[72,128].map(x=>`<circle cx="${x}" cy="98" r="12" fill="#fff" stroke="${ink}" stroke-width="2.5"/><circle cx="${x}" cy="98" r="3.5" fill="${ink}"/>`).join('')],
  glare:['Glare',()=>M(`<path d="M61 93 L83 99 Q72 108 61 93Z" fill="${ink}"/>`)],
  doll:['Doll',e=>[[72,-1],[128,1]].map(([x,d])=>`<ellipse cx="${x}" cy="99" rx="14" ry="15" fill="#fff"/><circle cx="${x}" cy="101" r="11" fill="${e}"/><circle cx="${x}" cy="101" r="6" fill="${ink}"/><circle cx="${x+3.5}" cy="96.5" r="3" fill="#fff"/><circle cx="${x-3}" cy="105" r="1.5" fill="#fff"/>`+st(`M${x-16} 97 Q${x} 80 ${x+16} 97`,ink,4.5)+st(`M${x+15*d} 94 L${x+21*d} 88 M${x+11*d} 89 L${x+15*d} 83`,ink,2.5)).join('')],
  dollsoft:['Doll, no lashes',e=>[72,128].map(x=>`<ellipse cx="${x}" cy="99" rx="14" ry="15" fill="#fff" stroke="${ink}" stroke-width="2"/><circle cx="${x}" cy="101" r="11" fill="${e}"/><circle cx="${x}" cy="101" r="6" fill="${ink}"/><circle cx="${x+3.5}" cy="96.5" r="3" fill="#fff"/><circle cx="${x-3}" cy="105" r="1.5" fill="#fff"/>`).join('')],
  laugh:['Laughing',()=>M(st('M64 90 L80 98 L64 106',ink,5))],
};
const BROWS={
  none:['None',()=>''],
  soft:['Soft',c=>M(st('M60 76 Q72 69 84 74',c,5))],
  raised:['Raised',c=>M(st('M60 70 Q72 60 84 67',c,5))],
  angry:['Angry',c=>M(st('M60 70 L86 80',c,6))],
  worried:['Worried',c=>M(st('M60 78 L84 70',c,5))],
  straight:['Straight',c=>M(st('M59 77 Q72 73 86 75',c,8))],
  thick:['Thick',c=>M(st('M59 75 Q72 66 85 73',c,9))],
  arched:['Arched',c=>M(st('M58 77 Q68 62 86 72',c,5))],
  uni:['Unibrow',c=>st('M58 76 Q72 67 100 74 Q128 67 142 76',c,7)],
  thin:['Thin',c=>M(st('M60 75 Q72 69 84 73',c,2.5))],
  bushy:['Bushy',c=>M(`<path d="M57 78 Q60 63 74 63 Q86 63 88 74 Q76 69 57 78Z" fill="${c}"/>`)],
  skeptic:['Skeptical',c=>st('M60 76 Q72 71 84 75',c,5)+st('M116 68 Q128 58 140 66',c,5)],
  dots:['Dots',c=>M(`<ellipse cx="72" cy="74" rx="7" ry="4" fill="${c}"/>`)],
};
const NOSE={
  none:['None',()=>''],
  button:['Button',s=>`<ellipse cx="100" cy="120" rx="7" ry="5" fill="${s}"/>`],
  line:['Line',s=>st('M101 106 Q93 121 103 124',s,4)],
  wide:['Wide',s=>st('M89 119 Q91 127 100 126 Q109 127 111 119',s,4)+`<circle cx="95" cy="121" r="2.2" fill="${s}"/><circle cx="105" cy="121" r="2.2" fill="${s}"/>`],
  pointy:['Pointy',s=>`<path d="M100 106 L92 124 L108 124Z" fill="${s}" stroke="${s}" stroke-width="3" stroke-linejoin="round"/>`],
  clown:['Clown',()=>`<circle cx="100" cy="119" r="9" fill="#ff3b3b"/><circle cx="97" cy="116" r="2.5" fill="#fff" opacity=".7"/>`],
  small:['Small',s=>`<circle cx="100" cy="120" r="3.5" fill="${s}"/>`],
  big:['Big',s=>`<ellipse cx="100" cy="118" rx="12" ry="9" fill="${s}"/><ellipse cx="96" cy="115" rx="3.5" ry="2.2" fill="#fff" opacity=".3"/>`],
  snub:['Snub',s=>M(`<ellipse cx="95" cy="121" rx="2.4" ry="3" fill="${s}"/>`)],
  hook:['Hooked',s=>st('M98 100 Q114 118 104 126 Q98 128 94 124',s,4)],
  piggy:['Piggy',s=>`<ellipse cx="100" cy="120" rx="11" ry="8" fill="#f4a3b4" stroke="${s}" stroke-width="2"/><ellipse cx="96" cy="120" rx="2" ry="3" fill="${s}"/><ellipse cx="104" cy="120" rx="2" ry="3" fill="${s}"/>`],
};
const grin=`<path d="M78 136 Q100 170 122 136Z" fill="${D}" stroke="${ink}" stroke-width="3" stroke-linejoin="round"/>`;
const MOUTH={
  smile:['Smile',()=>st('M80 138 Q100 156 120 138',ink,5)],
  grin:['Grin',()=>grin+`<path d="M81 138 H119 Q118 143 115 145 H85 Q82 143 81 138Z" fill="#fff"/>`],
  tongue:['Tongue',()=>grin+`<path d="M90 148 Q100 140 110 148 Q110 162 100 163 Q90 162 90 148Z" fill="#ff6f86" stroke="${ink}" stroke-width="2.5"/>`],
  open:['Wow',()=>`<ellipse cx="100" cy="145" rx="9" ry="11" fill="${D}" stroke="${ink}" stroke-width="3"/>`],
  ajar:['Parted',()=>`<path d="M89 147 Q100 141 111 146 Q101 154 89 147Z" fill="${D}" stroke="${ink}" stroke-width="2.5" stroke-linejoin="round"/>`],
  pout:['Pout',()=>`<path d="M88 146 Q100 139 112 146 Q100 153 88 146Z" fill="#b8676a" stroke="${ink}" stroke-width="2.5" stroke-linejoin="round"/>`],
  calm:['Calm',()=>st('M89 145 Q100 149 111 145',ink,4)],
  flat:['Flat',()=>st('M86 145 H114',ink,5)],
  sad:['Sad',()=>st('M82 151 Q100 135 118 151',ink,5)],
  smirk:['Smirk',()=>st('M84 145 Q104 151 118 136',ink,5)],
  teeth:['Teeth',()=>`<rect x="80" y="137" width="40" height="16" rx="7" fill="#fff" stroke="${ink}" stroke-width="3"/><path d="M81 145 H119 M90 138 V152 M100 138 V152 M110 138 V152" stroke="${ink}" stroke-width="1.8"/>`],
  braces:['Braces',()=>grin+`<path d="M81 138 H119 Q118 143 115 145 H85 Q82 143 81 138Z" fill="#fff"/><path d="M84 141 H116" stroke="#8d939e" stroke-width="2"/>`+[88,96,104,112].map(x=>`<rect x="${x-2}" y="139" width="4" height="4" fill="#8d939e"/>`).join('')],
  retainer:['Retainer',()=>grin+`<path d="M81 138 H119 Q118 143 115 145 H85 Q82 143 81 138Z" fill="#fff"/><path d="M86 143 Q82 143 82 139 M114 143 Q118 143 118 139" fill="none" stroke="#b8bec8" stroke-width="2" stroke-linecap="round"/><path d="M85 142 Q100 145 115 142" fill="none" stroke="#d0258f" stroke-width="3.2" stroke-linecap="round"/>`],
  kiss:['Kiss',()=>`<path d="M96 138 Q106 138 102 144 Q108 148 100 153" fill="none" stroke="${ink}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>`],
  wobbly:['Wobbly',()=>st('M82 146 Q88 140 94 146 Q100 152 106 146 Q112 140 118 146',ink,4)],
  cat:['Cat',()=>st('M82 140 Q91 150 100 141 Q109 150 118 140',ink,5)],
  gap:['Gap tooth',()=>grin+`<path d="M81 138 H119 Q118 143 115 145 H85 Q82 143 81 138Z" fill="#fff"/><rect x="98" y="137" width="4" height="9" fill="${D}"/>`],
  beam:['Open smile',()=>grin],
  fangs:['Fangs',()=>grin+`<path d="M86 138 L91 149 L96 138Z M104 138 L109 149 L114 138Z" fill="#fff"/>`],
  shout:['Shout',()=>`<ellipse cx="100" cy="148" rx="16" ry="13" fill="${D}" stroke="${ink}" stroke-width="3"/><path d="M90 156 Q100 148 110 156 Q100 161 90 156Z" fill="#ff6f86"/>`],
  zip:['Zipped',()=>st('M82 145 H118',ink,4)+st([88,94,100,106,112].map(x=>`M${x} 140 V150`).join(' '),ink,2)],
};
const EARS={
  none:['None',()=>''],
  round:['Round',(k,s)=>M(`<circle cx="33" cy="110" r="14" fill="${k}"/>`+st('M29 104 Q37 110 31 118',s,3))],
  big:['Big',(k,s)=>M(`<circle cx="30" cy="108" r="21" fill="${k}"/>`+st('M24 100 Q36 108 27 120',s,3.5))],
  pointy:['Elf',(k,s)=>M(`<path d="M40 96 Q16 76 6 70 Q12 108 38 128Z" fill="${k}"/>`+st('M30 98 Q20 92 16 88 Q20 106 32 116',s,3))],
  stud:['Earrings',(k,s)=>M(`<circle cx="33" cy="110" r="14" fill="${k}"/>`+st('M29 104 Q37 110 31 118',s,3)+`<circle cx="30" cy="125" r="4.2" fill="#f0c43c" stroke="#b88a14" stroke-width="1.2"/>`)],
  small:['Small',(k,s)=>M(`<circle cx="35" cy="110" r="10" fill="${k}"/>`+st('M32 106 Q37 110 33 115',s,2.5))],
  hoop:['Hoops',(k,s)=>M(`<circle cx="33" cy="110" r="14" fill="${k}"/>`+st('M29 104 Q37 110 31 118',s,3)+`<circle cx="31" cy="132" r="8" fill="none" stroke="#f0c43c" stroke-width="2.8"/>`)],
  cat:['Cat',k=>M(`<path d="M36 76 L40 6 L92 40Z" fill="${k}"/><path d="M46 56 L48 24 L76 42Z" fill="#ff9fb2"/>`)],
};
const BEARD={
  none:['None',()=>''],
  stubble:['Stubble',c=>`<path d="M36.8 135 A70 70 0 0 0 163.2 135 Q150 160 100 160 Q50 160 36.8 135Z" fill="${c}" opacity=".28"/>`],
  full:['Full',c=>`<path d="M32 108 Q34 186 100 186 Q166 186 168 108 Q156 164 100 162 Q44 164 32 108Z" fill="${c}"/>`+mus(c)],
  mustache:['Mustache',c=>mus(c)],
  goatee:['Goatee',c=>`<path d="M86 154 Q100 150 114 154 Q112 174 100 176 Q88 174 86 154Z" fill="${c}"/>`],
  chin:['Chin strap',c=>st('M36 120 Q46 172 100 174 Q154 172 164 120',c,7)],
  handlebar:['Handlebar',c=>`<path d="M100 132 Q86 126 76 134 Q66 142 60 130 Q60 148 78 143 Q90 139 100 136 Q110 139 122 143 Q140 148 140 130 Q134 142 124 134 Q114 126 100 132Z" fill="${c}"/>`],
  vandyke:['Van Dyke',c=>mus(c)+`<path d="M86 154 Q100 150 114 154 Q112 174 100 176 Q88 174 86 154Z" fill="${c}"/>`],
  soul:['Soul patch',c=>`<path d="M94 155 Q100 152 106 155 L102 165 H98Z" fill="${c}"/>`],
  sideburns:['Sideburns',c=>M(`<path d="M31 94 L43 94 L45 134 Q37 132 33 124Z" fill="${c}"/>`)],
  wizard:['Wizard',c=>`<path d="M40 128 Q42 194 100 198 Q158 194 160 128 Q150 162 100 160 Q50 162 40 128Z" fill="${c}"/>`+mus(c)],
};
const GL={
  none:['None',()=>''],
  round:['Round',()=>`<g fill="none" stroke="${ink}" stroke-width="3.5"><circle cx="72" cy="98" r="17"/><circle cx="128" cy="98" r="17"/><path d="M89 96 Q100 89 111 96 M55 95 L32 90 M145 95 L168 90"/></g>`],
  square:['Square',()=>`<g fill="none" stroke="${ink}" stroke-width="3.5" stroke-linejoin="round"><rect x="53" y="84" width="38" height="28" rx="6"/><rect x="109" y="84" width="38" height="28" rx="6"/><path d="M91 95 Q100 90 109 95 M53 94 L32 90 M147 94 L168 90"/></g>`],
  thin:['Thin',()=>`<g fill="none" stroke="#3b3b44" stroke-width="2.5" stroke-linejoin="round"><rect x="55" y="87" width="34" height="23" rx="9"/><rect x="111" y="87" width="34" height="23" rx="9"/><path d="M89 96 Q100 91 111 96 M55 95 L32 91 M145 95 L168 91"/></g>`],
  shades:['Shades',()=>`<g stroke="${ink}" stroke-width="3" stroke-linejoin="round"><path d="M50 86 H94 Q94 112 74 112 Q52 112 50 86Z M106 86 H150 Q148 112 126 112 Q106 112 106 86Z" fill="#141428"/><path d="M94 90 H106 M50 88 L32 90 M150 88 L168 90" fill="none"/></g><path d="M58 92 L66 92 M114 92 L122 92" stroke="#fff" stroke-width="3" opacity=".5" stroke-linecap="round"/>`],
  sport:['Sport',()=>`<path d="M42 88 Q100 78 158 88 Q158 108 132 110 Q112 110 100 101 Q88 110 68 110 Q42 108 42 88Z" fill="#1f6fd8" stroke="${ink}" stroke-width="3" stroke-linejoin="round"/><path d="M42 89 L32 91 M158 89 L168 91" stroke="${ink}" stroke-width="3"/><path d="M58 92 Q70 88 82 90" fill="none" stroke="#fff" stroke-width="3" opacity=".5" stroke-linecap="round"/>`],
  heart:['Heart',()=>`<g stroke="${ink}" stroke-width="3" stroke-linejoin="round">${[72,128].map(x=>`<path d="M${x} 116 C${x-30} 100 ${x-18} 74 ${x} 88 C${x+18} 74 ${x+30} 100 ${x} 116Z" fill="#e8344e" fill-opacity=".85"/>`).join('')}<path d="M92 94 Q100 89 108 94 M47 92 L32 90 M153 92 L168 90" fill="none"/></g>`],
  monocle:['Monocle',()=>`<circle cx="128" cy="98" r="17" fill="#fff" fill-opacity=".15" stroke="#c9a227" stroke-width="3.5"/><path d="M143 106 Q154 140 140 172" fill="none" stroke="#c9a227" stroke-width="2"/>`],
  aviator:['Aviator',()=>`<g stroke="#c9a227" stroke-width="3" stroke-linejoin="round"><path d="M52 88 H92 Q94 114 74 116 Q52 114 52 88Z M108 88 H148 Q148 114 126 116 Q106 114 108 88Z" fill="#6b4a2b" fill-opacity=".55"/><path d="M92 90 Q100 86 108 90 M52 89 L32 90 M148 89 L168 90" fill="none"/></g>`],
  cateye:['Cat-eye',()=>M(`<path d="M50 82 Q54 112 74 112 Q90 112 92 94 Q76 86 50 82Z" fill="none" stroke="${ink}" stroke-width="4.5" stroke-linejoin="round"/>`+st('M50 86 L32 90',ink,3))+st('M92 95 Q100 90 108 95',ink,3)],
  goggles:['Goggles',()=>`<path d="M30 96 H170" stroke="#2fb38a" stroke-width="8"/>`+[72,128].map(x=>`<circle cx="${x}" cy="98" r="18" fill="#bfe8ff" fill-opacity=".55" stroke="#2b2b33" stroke-width="5"/>`).join('')],
  star:['Star',()=>`<g stroke="${ink}" stroke-width="2.5" stroke-linejoin="round">${[72,128].map(x=>`<polygon points="${starP(x,98,24,11)}" fill="#ff5fa8" fill-opacity=".8"/>`).join('')}<path d="M93 96 Q100 91 107 96 M50 94 L32 90 M150 94 L168 90" fill="none"/></g>`],
};
const CH={
  none:['None',()=>''],
  blush:['Blush',()=>M(`<ellipse cx="58" cy="127" rx="12" ry="7" fill="#ff6f86" opacity=".42"/>`)],
  freckles:['Freckles',s=>M([[56,120],[64,126],[51,128],[63,117],[58,131]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="1.9" fill="${s}"/>`).join(''))],
  sweat:['Sweat',()=>`<path d="M154 100 Q146 114 154 120 Q162 114 154 100Z" fill="#5bc0f0" stroke="#2a8bc0" stroke-width="1.5"/>`],
  mole:['Mole',()=>`<circle cx="122" cy="133" r="2.6" fill="#4a2e1e"/>`],
  plaster:['Plaster',()=>`<g transform="rotate(-20 134 126)"><rect x="120" y="120" width="28" height="12" rx="5" fill="#f3c9a0" stroke="#c99a6a" stroke-width="1.5"/><rect x="129" y="121" width="10" height="10" fill="#e8b98a"/></g>`],
  rosy:['Rosy',()=>M(`<circle cx="56" cy="128" r="11" fill="#ff4d6d" opacity=".3"/>`)],
  whiskers:['Whiskers',()=>M(st('M38 120 L62 125 M38 132 L62 130',ink,2.5))],
  scar:['Scar',s=>st('M124 114 L142 140',s,3)+st('M128 126 L136 122 M133 133 L141 129',s,2.2)],
  paint:['Face paint',()=>M(`<rect x="54" y="113" width="22" height="5" rx="2.5" fill="#e2483d"/><rect x="56" y="121" width="18" height="5" rx="2.5" fill="#2f6fb0"/>`)],
  sparkles:['Sparkles',()=>[[150,72,9,3.5],[160,90,5,2],[44,140,6,2.4]].map(([x,y,R,r])=>`<polygon points="${starP(x,y,R,r)}" fill="#ffc928"/>`).join('')],
};
const cap=(c,b)=>`<path d="M30 86 Q28 22 100 22 Q172 22 170 86 Q100 72 30 86Z" fill="${c}"/><path d="M60 40 Q100 30 140 40" fill="none" stroke="${b}" stroke-width="2" opacity=".5"/><circle cx="100" cy="24" r="4" fill="${b}"/><path d="M34 82 Q100 64 166 82 Q170 94 156 94 Q100 80 44 94 Q30 94 34 82Z" fill="${b}"/>`;
const HAT={
  none:['None',()=>''],
  cap:['White cap',()=>cap('#f7f7f4','#dcdcd6')],
  capb:['Black cap',()=>cap('#26262c','#3a3a42')],
  beanie:['Beanie',()=>`<path d="M30 90 Q28 22 100 20 Q172 22 170 90Z" fill="#e2483d"/><rect x="26" y="76" width="148" height="20" rx="10" fill="#c23a31"/><circle cx="100" cy="18" r="10" fill="#f2f0ea"/>`],
  headband:['Headband',()=>`<path d="M38 72 Q100 40 162 72 L164 86 Q100 54 36 86Z" fill="#f7f7f4"/><path d="M37 79 Q100 47 163 79" fill="none" stroke="#e2483d" stroke-width="4"/>`],
  visor:['Visor',()=>`<g transform="translate(0 -8)"><path d="M36 76 Q100 44 164 76 L165 88 Q100 58 35 88Z" fill="#f7f7f4"/><path d="M38 84 Q100 58 162 84 Q172 100 154 100 Q100 78 46 100 Q28 100 38 84Z" fill="#cddc24"/></g>`],
  bucket:['Bucket',()=>`<path d="M42 78 Q44 22 100 20 Q156 22 158 78Z" fill="#d9c39a"/><path d="M42 66 Q100 56 158 66 L158 76 Q100 66 42 76Z" fill="#8a6d3b"/><path d="M20 86 Q100 60 180 86 Q182 98 166 96 Q100 78 34 96 Q18 98 20 86Z" fill="#c4ab7e"/>`],
  bandana:['Bandana',()=>`<path d="M166 80 L190 70 L186 96Z" fill="#2f6fb0"/><path d="M30 88 Q28 24 100 22 Q172 24 170 88 Q100 70 30 88Z" fill="#2f6fb0"/>`+[[70,44],[100,36],[130,44],[56,66],[86,58],[116,58],[146,66]].map(([x,y])=>`<circle cx="${x}" cy="${y}" r="3" fill="#fff" opacity=".85"/>`).join('')],
  cowboy:['Cowboy',()=>`<path d="M46 80 Q44 26 70 22 Q100 34 130 22 Q156 26 154 80Z" fill="#a8693a"/><path d="M46 68 Q100 76 154 68 L154 80 Q100 86 46 80Z" fill="#4a2e1e"/><path d="M8 72 Q40 90 100 80 Q160 90 192 72 Q192 94 100 96 Q8 94 8 72Z" fill="#8a5631"/>`],
  crown:['Crown',()=>`<path d="M50 54 L54 14 L78 38 L100 6 L122 38 L146 14 L150 54Z" fill="#f0c43c" stroke="#b88a14" stroke-width="3" stroke-linejoin="round"/><circle cx="100" cy="42" r="5" fill="#e8344e"/><circle cx="72" cy="46" r="3.5" fill="#3f6fd8"/><circle cx="128" cy="46" r="3.5" fill="#3f6fd8"/>`],
  party:['Party',()=>`<path d="M72 48 L100 6 L128 48Z" fill="#7a3fbf"/><path d="M86 27 L114 27 M80 37 L120 37" stroke="#ffc928" stroke-width="4"/><circle cx="100" cy="7" r="7" fill="#ffc928"/>`],
  halo:['Halo',()=>`<ellipse cx="100" cy="16" rx="40" ry="9" fill="none" stroke="#ffd84a" stroke-width="5"/>`],
};
const SKINSET=Object.fromEntries(SKIN.map(([v,l])=>[v,[l]]));

function render(s,vb='0 0 200 200'){
  const k=s.skin,sh=shade(k,.78),[hb,hf]=HAIR[s.hair][1](s.hairC);
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${vb}">${hb}${EARS[s.ears][1](k,sh)}<circle cx="100" cy="105" r="70" fill="${k}"/><ellipse cx="76" cy="64" rx="24" ry="11" fill="#fff" opacity=".22" transform="rotate(-24 76 64)"/>${CH[s.cheeks][1](shade(k,.6))}${BEARD[s.beard][1](s.hairC)}${hf}${BROWS[s.brows][1](s.hairC)}${HAT[s.hat][1]()}${EYES[s.eyes][1](s.eyeC)}${NOSE[s.nose][1](sh)}${MOUTH[s.mouth][1]()}${GL[s.glasses][1]()}</svg>`;
}

const TABS=[
  {id:'skin',label:'Skin',key:'skin',set:SKINSET,sw:['skin',[],'Custom skin tone']},
  {id:'hair',label:'Hair',key:'hair',set:HAIR,sw:['hairC',HC,'Hair colour']},
  {id:'eyes',label:'Eyes',key:'eyes',set:EYES,vb:'40 62 120 76',sw:['eyeC',EC,'Eye colour (for Big eyes)']},
  {id:'brows',label:'Brows',key:'brows',set:BROWS,vb:'40 52 120 76'},
  {id:'nose',label:'Nose',key:'nose',set:NOSE,vb:'58 92 84 60'},
  {id:'mouth',label:'Mouth',key:'mouth',set:MOUTH,vb:'56 112 88 64'},
  {id:'ears',label:'Ears',key:'ears',set:EARS},
  {id:'beard',label:'Beard',key:'beard',set:BEARD,vb:'14 84 172 108'},
  {id:'glasses',label:'Glasses',key:'glasses',set:GL,vb:'22 58 156 80'},
  {id:'hat',label:'Hat',key:'hat',set:HAT},
  {id:'cheeks',label:'Cheeks',key:'cheeks',set:CH,vb:'30 84 140 76'},
];
const VAL={skin:null,hair:HAIR,hairC:null,eyes:EYES,eyeC:null,brows:BROWS,nose:NOSE,mouth:MOUTH,ears:EARS,beard:BEARD,glasses:GL,cheeks:CH,hat:HAT};
const DEF={skin:'#8d5524',hair:'afro',hairC:'#1d1a19',eyes:'big',eyeC:'#5a3a22',brows:'soft',nose:'button',mouth:'smile',ears:'round',beard:'none',glasses:'none',cheeks:'none',hat:'none'};
const KEY='emoji-maker-v1';
const clean=(o,fb)=>{const r={...fb};if(o&&typeof o==='object')for(const k in DEF){const v=o[k];if(typeof v==='string'&&(VAL[k]?Object.hasOwn(VAL[k],v):HEX.test(v)))r[k]=v}return r};
const B='#1d1a19';
const LBL=['Bank','Diew','Zid','Nine','Fight','Moo','Arm','Ohm','Golf','Prew','Nat','Aey','Harry','Matas'];
const CREW0=[
  {skin:'#e8b68a',hair:'messy',hairC:B,eyes:'side',brows:'worried',nose:'piggy',mouth:'grin',ears:'small',cheeks:'sweat'},
  {skin:'#e0ac69',hair:'shaggy',hairC:B,eyes:'dot',nose:'line',mouth:'grin'},
  {skin:'#3d2314',hair:'bald',hairC:B,eyes:'sparkle',brows:'none',nose:'snub',mouth:'smile',glasses:'round',hat:'cap',beard:'mustache'},
  {skin:'#ffdbac',hair:'neat',hairC:B,eyes:'big',eyeC:B,brows:'thick',nose:'line',mouth:'grin',ears:'big'},
  {skin:'#ffdbac',hair:'shaggy',hairC:'#7c2f1a',eyes:'big',eyeC:'#5a3a22',brows:'raised',nose:'button',mouth:'teeth'},
  {skin:'#e6b17e',hair:'neat',hairC:B,eyes:'dot',nose:'button',mouth:'smile',glasses:'thin'},
  {skin:'#d6a070',hair:'buzz',hairC:B,eyes:'happy',nose:'wide',mouth:'smile',hat:'cap',beard:'stubble',cheeks:'blush'},
  {skin:'#e2ad7c',hair:'bangs',hairC:B,eyes:'happy',nose:'button',mouth:'grin'},
  {skin:'#c9a274',hair:'crop',hairC:B,eyes:'side',brows:'angry',nose:'clown',mouth:'grin',ears:'stud',glasses:'thin',beard:'stubble',hat:'capb'},
  {skin:'#e0ac69',hair:'long',hairC:'#7c2f1a',eyes:'side',eyeC:'#5a3a22',brows:'worried',nose:'clown',mouth:'smirk',glasses:'shades',cheeks:'freckles',hat:'cap'},
  {skin:'#efc49d',hair:'fringe',hairC:B,eyes:'sleepy',brows:'soft',nose:'button',mouth:'ajar'},
  {skin:'#e0ac69',hair:'long',hairC:'#4a2e1e',eyes:'dot',eyeC:B,brows:'soft',nose:'wide',mouth:'retainer',ears:'stud'},
  {skin:'#d9a882',hair:'swept',hairC:B,eyes:'dot',brows:'straight',nose:'button',mouth:'smile'},
  {skin:'#ffdbac',hair:'tousled',hairC:'#4a2e1e',eyes:'dot',brows:'soft',nose:'button',mouth:'beam'},
].map(c=>({...DEF,brows:'soft',...c}));
// Generic guest faces for the session card maker (docs/book/); exported by render_emojis.py, not editable.
const GLBL=['Guest Boy','Guest Girl'];
const GUEST0=[
  {skin:'#e0ac7e',hair:'short',hairC:'#3b2a20',eyes:'dot',nose:'button',mouth:'smile',hat:'capb'},
  {skin:'#f1c7a0',hair:'long',hairC:'#3b2a20',eyes:'big',eyeC:'#3b2a20',nose:'button',mouth:'smile',cheeks:'blush'},
].map(c=>({...DEF,brows:'soft',...c}));
// Four custom guests, edited on the emoji maker and seated on the session card maker. Not exported as files:
// both pages draw them live from this browser's localStorage, falling back to these starting faces.
const SLOT0=[
  {skin:'#e0ac69',hair:'crop',hairC:B,eyes:'dot',nose:'button',mouth:'grin'},
  {skin:'#ffdbac',hair:'bob',hairC:'#4a2e1e',eyes:'big',nose:'button',mouth:'smile'},
  {skin:'#c68642',hair:'curly',hairC:B,eyes:'happy',nose:'wide',mouth:'grin'},
  {skin:'#f1c27d',hair:'ponytail',hairC:'#8a5631',eyes:'dot',nose:'button',mouth:'smile',cheeks:'blush'},
].map(c=>({...DEF,brows:'soft',...c}));
// Face <-> link text: every field in KEYS order, joined with "." and without "#".
const KEYS=Object.keys(DEF);
const enc=s=>KEYS.map(k=>s[k].replace('#','')).join('.');
const dec=(str,fb)=>{const p=String(str).split('.'),o={};KEYS.forEach((k,i)=>{if(p[i])o[k]=VAL[k]?p[i]:'#'+p[i]});return clean(o,fb)};
const GUEST_KEY=KEY+'-guests';
const loadGuests=()=>{let o=null;try{o=JSON.parse(localStorage.getItem(GUEST_KEY)||'null')}catch(e){}return SLOT0.map((d,i)=>clean(Array.isArray(o)?o[i]:null,d))};
const saveGuests=g=>{try{localStorage.setItem(GUEST_KEY,JSON.stringify(g))}catch(e){}};
return {SKIN,HC,EC,HAIR,EYES,BROWS,NOSE,MOUTH,EARS,BEARD,GL,CH,HAT,HEX,TABS,DEF,KEY,KEYS,B,LBL,CREW0,GLBL,GUEST0,SLOT0,GUEST_KEY,render,clean,enc,dec,loadGuests,saveGuests};
})();
