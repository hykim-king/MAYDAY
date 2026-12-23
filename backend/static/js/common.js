/* =====================================================================
 * MAYDAY 공통 스크립트
 *  - 화면 이름 · URL 이동(go) · 공통 화면 틀(render)
 *  - 예시 데이터 (나중에 Fetch API 로 바꿀 부분)
 *  - 공통 UI 조각 (카드, 표, 차트, 캐릭터 등)
 * 각 페이지 템플릿은 pageView() 를 정의하고, base.html 이 render() 를 호출한다.
 * ===================================================================== */

/* ===== 화면 이름 (화면 흐름도 기준) ===== */
const names={login:'로그인',signup:'회원가입',dashboard:'대시보드',events:'이상탐지 내역',event:'이상 상세 조회',flights:'비행 기록',report:'비행 상세 리포트',drones:'드론 관리',drone:'드론 상세 정보',work:'유지보수 상세 및 처리',members:'회원관리'};
const menus=['dashboard','events','flights','drones','members'];
const ADMIN_PAGES=['members'];   // 관리자(ROLE_CD=ADMIN)에게만 메뉴를 보여 줄 화면
const parent={event:'events',report:'flights',drone:'drones',work:'drones'};
const BARE_PAGES=['dashboard','login','signup'];   // 왼쪽 메뉴 없이 그리는 화면

/* ===== 화면 이름 → URL (backend/routers/view_router.py 와 맞춤) ===== */
const ROUTES={login:'/login',signup:'/signup',dashboard:'/',
 events:'/events',event:id=>`/events/${id}`,
 flights:'/flights',report:id=>`/flights/${id}`,
 drones:'/drones',drone:id=>`/drones/${id}`,
 work:id=>`/maintenance/${id}`,
 members:'/members'};

/* 화면 이동. msg 를 주면 다음 화면 위쪽에 안내 문구로 보여 준다. */
function go(p,id,msg){
 if(msg)sessionStorage.setItem('mayday_flash',msg);
 const r=ROUTES[p];location.href=typeof r==='function'?r(encodeURIComponent(id)):r;}

/* ===== 화면 상태 ===== */
let editing=false,confirmDel=false,addOpen=false;
let flash=sessionStorage.getItem('mayday_flash')||'';sessionStorage.removeItem('mayday_flash');

/* ===== 예시 데이터를 화면 사이에서 유지 (Fetch API 붙이기 전 임시) ===== */
const store={
 load(k,d){try{return JSON.parse(sessionStorage.getItem('mayday_'+k))||d}catch(e){return d}},
 save(k,v){sessionStorage.setItem('mayday_'+k,JSON.stringify(v))}};

/* ===== 예시 데이터: 최종 ERD 컬럼 이름 그대로 (소문자) ===== */
const MEMBERS=store.load('members',[   // TB_MEMBER (PASSWORD_HASH 는 화면에 안 보임)
 {member_id:'admin01',member_name:'관리자1',email:'admin01@example.com',role_cd:'ADMIN'},
 {member_id:'admin02',member_name:'관리자2',email:'admin02@example.com',role_cd:'ADMIN'},
 {member_id:'user01',member_name:'사용자1',email:'user01@example.com',role_cd:'USER'},
 {member_id:'user02',member_name:'사용자2',email:'user02@example.com',role_cd:'USER'}]);
/* 로그인한 사람 (로그인 기능 전 임시: 로그인 화면에서 고른 회원을 sessionStorage 에 둔다) */
const ME=MEMBERS.find(m=>m.member_id===store.load('me','admin01'))||MEMBERS[0];
const isAdmin=()=>ME.role_cd==='ADMIN';
const roleName=r=>r==='ADMIN'?'관리자':'사용자';
const DRONES=store.load('drones',[   // TB_DRONE (+ 캐릭터 색은 화면용)
 {drone_id:'DR-01',drone_name:'시미',model_name:'ArduCopter 쿼드콥터',purpose:'센서 고장 주입 실험',use_yn:'Y',reg_dt:'2026-12-01',color:'#4A2FA8',bg:'#EEE7FF',face:'#C9B8FF'},
 {drone_id:'DR-02',drone_name:'쿼디',model_name:'ArduCopter 쿼드콥터',purpose:'경로 비행 테스트',use_yn:'Y',reg_dt:'2026-12-01',color:'#1F4FB8',bg:'#E0EEFF',face:'#A9CCFF'},
 {drone_id:'DR-03',drone_name:'헥시',model_name:'ArduCopter 헥사콥터',purpose:'정상 비행 기준 수집',use_yn:'Y',reg_dt:'2026-12-02',color:'#A3285A',bg:'#FFE6EF',face:'#FFC2D6'},
 {drone_id:'DR-04',drone_name:'포포',model_name:'ArduCopter 쿼드콥터',purpose:'예비 기체',use_yn:'N',reg_dt:'2026-11-20',color:'#5A6A86',bg:'#EEF1F6',face:'#D5DCE8'}]);
const FLIGHTS=[  // TB_FLIGHT (최신순)
 {flight_id:'FLT-023',drone_id:'DR-01',member_id:'admin01',flight_name:'GPS 고장 주입 비행',start_dt:'2026-12-18 10:20',end_dt:'2026-12-18 10:22',duration_sec:160,total_dist_m:820,max_alt_m:82.1,avg_speed_ms:5.1,max_speed_ms:9.8,home_lat:37.5563,home_lon:126.9220,anomaly_cnt:2,fault_start_sec:71,analyzed:true},
 {flight_id:'FLT-022',drone_id:'DR-02',member_id:'user01',flight_name:'사각 경로 비행',start_dt:'2026-12-18 09:10',end_dt:'2026-12-18 09:13',duration_sec:192,total_dist_m:1040,max_alt_m:60.4,avg_speed_ms:5.4,max_speed_ms:8.9,home_lat:37.5560,home_lon:126.9231,anomaly_cnt:0,fault_start_sec:null,analyzed:true},
 {flight_id:'FLT-021',drone_id:'DR-02',member_id:'user01',flight_name:'착륙 충격 테스트',start_dt:'2026-12-17 16:30',end_dt:'2026-12-17 16:32',duration_sec:135,total_dist_m:540,max_alt_m:35.0,avg_speed_ms:4.0,max_speed_ms:7.2,home_lat:37.5558,home_lon:126.9225,anomaly_cnt:1,fault_start_sec:45,analyzed:true},
 {flight_id:'FLT-020',drone_id:'DR-03',member_id:'admin02',flight_name:'정상 기준 비행',start_dt:'2026-12-17 14:05',end_dt:'2026-12-17 14:09',duration_sec:250,total_dist_m:1320,max_alt_m:70.2,avg_speed_ms:5.3,max_speed_ms:8.1,home_lat:37.5561,home_lon:126.9219,anomaly_cnt:0,fault_start_sec:null,analyzed:true},
 {flight_id:'FLT-019',drone_id:'DR-01',member_id:'admin01',flight_name:'고도 유지 비행',start_dt:'2026-12-16 11:00',end_dt:'2026-12-16 11:03',duration_sec:180,total_dist_m:910,max_alt_m:75.5,avg_speed_ms:5.0,max_speed_ms:9.1,home_lat:37.5563,home_lon:126.9220,anomaly_cnt:0,fault_start_sec:null,analyzed:false}];
const TYPES={1:'GPS',2:'가속도계',3:'자이로',4:'지자기',5:'기압계',6:'원격 제어'};   // TB_ANOMALY_TYPE
const CHECKS={   // TB_CHECK_TYPE: SENSOR_COLUMN → TYPE_CD, CHECK_ITEM
 GPS_NSats:{type_cd:1,check_item:'GPS 안테나 연결 상태와 주변 수신 환경(건물·금속 구조물)을 확인하세요.'},
 IMU_GyrX:{type_cd:3,check_item:'자이로 센서를 다시 보정(캘리브레이션)하고 비행 컨트롤러가 단단히 고정됐는지 확인하세요.'},
 IMU_AccZ:{type_cd:2,check_item:'가속도계를 다시 보정하고 진동 흡수 댐퍼 상태를 확인하세요.'}};
const EVENTS=[   // TB_ANOMALY_EVENT (level 은 TB_ANOMALY_SCORE.ANOMALY_LEVEL 중 가장 높은 값)
 {event_id:101,sensor_column:'GPS_NSats',flight_id:'FLT-023',type_cd:1,start_sec:71,end_sec:73,sample_cnt:3,max_score:92.3,latitude:37.5571,longitude:126.9236,reg_dt:'2026-12-18 10:23',level:'DANGER'},
 {event_id:102,sensor_column:'IMU_GyrX',flight_id:'FLT-023',type_cd:3,start_sec:115,end_sec:125,sample_cnt:11,max_score:88.1,latitude:37.5575,longitude:126.9244,reg_dt:'2026-12-18 10:23',level:'DANGER'},
 {event_id:103,sensor_column:'IMU_AccZ',flight_id:'FLT-021',type_cd:2,start_sec:45,end_sec:49,sample_cnt:5,max_score:56.2,latitude:37.5559,longitude:126.9227,reg_dt:'2026-12-17 16:33',level:'WARN'}];
const MAINT=store.load('maint',[    // TB_MAINTENANCE (최신순)
 {maint_id:201,drone_id:'DR-01',event_id:102,req_reason:'자이로 X축 값이 10초 동안 튀었어요. 센서 보정과 고정 상태 점검 부탁해요.',reg_dt:'2026-12-18 10:45'},
 {maint_id:202,drone_id:'DR-02',event_id:103,req_reason:'착륙할 때 가속도 Z축 충격이 커요. 댐퍼 확인 부탁해요.',reg_dt:'2026-12-17 17:10'},
 {maint_id:200,drone_id:'DR-03',event_id:null,req_reason:'정기 점검: 프로펠러 마모 확인',reg_dt:'2026-12-10 09:00'}]);

/* ===== 코드 → 화면 글자 ===== */
const PALETTE=[   // 새로 추가한 드론의 캐릭터 색 (화면용, DB 컬럼 아님)
 {color:'#0F766E',bg:'#DDF5EF',face:'#9FE3D3'},{color:'#8A5A00',bg:'#FFF1CC',face:'#FFD98A'},{color:'#B4441B',bg:'#FFE6DA',face:'#FFBFA3'},
 {color:'#4A2FA8',bg:'#EEE7FF',face:'#C9B8FF'},{color:'#1F4FB8',bg:'#E0EEFF',face:'#A9CCFF'},{color:'#A3285A',bg:'#FFE6EF',face:'#FFC2D6'}];
const nextDroneId=()=>'DR-'+String(Math.max(...DRONES.map(d=>+d.drone_id.slice(3)))+1).padStart(2,'0');   // DRONE_ID(SEQ) 흉내
const nextPalette=()=>PALETTE[(DRONES.length-4+PALETTE.length*10)%PALETTE.length];
const LEVEL={DANGER:['위험','red'],WARN:['주의','amber']};   // TB_ANOMALY_SCORE.ANOMALY_LEVEL
const BLUE={color:'#2B5BD7',face:'#A9CCFF',bg:'#E0EEFF'};
/* d: 색, w: 너비(px), mood: happy | sad | repair, xy: 지도 안에 넣을 때 위치 */
function bot(d,w=132,mood='happy',xy=''){const k=d.color;const mouth={happy:`<path d="M59 66q7 7 14 0" stroke="${k}" stroke-width="3" stroke-linecap="round"/>`,sad:`<path d="M59 70q7-6 14 0" stroke="${k}" stroke-width="3" stroke-linecap="round"/><path d="M98 34q5 7 0 11q-5-4 0-11z" fill="#8FD3FF" stroke="${k}" stroke-width="2"/>`,repair:`<path d="M60 68h12" stroke="${k}" stroke-width="3" stroke-linecap="round"/><g transform="rotate(-25 84 42)"><rect x="74" y="37" width="22" height="10" rx="4" fill="#FFE7C2" stroke="${k}" stroke-width="2"/><path d="M85 39v6M82 42h6" stroke="#E7A26B" stroke-width="2" stroke-linecap="round"/></g>`}[mood];
 return `<svg ${xy} width="${w}" height="${Math.round(w*96/132)}" viewBox="0 0 132 96" fill="none" aria-hidden="true"><ellipse cx="24" cy="14" rx="20" ry="5" fill="#fff" stroke="${k}" stroke-width="2.5"/><ellipse cx="108" cy="14" rx="20" ry="5" fill="#fff" stroke="${k}" stroke-width="2.5"/><path d="M24 19v8M108 19v8M24 27l20 16M108 27l-20 16" stroke="${k}" stroke-width="3" stroke-linecap="round"/><rect x="36" y="34" width="60" height="46" rx="22" fill="${d.face}" stroke="${k}" stroke-width="3"/><circle cx="54" cy="56" r="4.5" fill="${k}"/><circle cx="78" cy="56" r="4.5" fill="${k}"/><circle cx="55.5" cy="54.5" r="1.4" fill="#fff"/><circle cx="79.5" cy="54.5" r="1.4" fill="#fff"/><ellipse cx="46" cy="65" rx="4.5" ry="3" fill="#FF9DB5" opacity=".8"/><ellipse cx="86" cy="65" rx="4.5" ry="3" fill="#FF9DB5" opacity=".8"/>${mouth}</svg>`}

/* ===== 아이콘 ===== */
const ICON={dashboard:'<path d="M4 11l8-7 8 7v9h-5v-6H9v6H4z"/>',monitor:'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/><path d="M12 12l7-7M16 5h3v3"/>',flights:'<path d="M4 20L10 12 15 14 20 4"/><circle cx="4" cy="20" r="2"/><circle cx="20" cy="4" r="2"/>',events:'<path d="M12 3l9.5 17h-19z"/><path d="M12 10v4M12 17v.5"/>',maintenance:'<path d="M15 4a5 5 0 0 0-6 6L3 16a3 3 0 0 0 4 4l6-6a5 5 0 0 0 6-6l-3 3-3-3z"/>',drones:'<rect x="8" y="10" width="8" height="7" rx="3"/><path d="M8 11L5 7M16 11l3-4M2 6h6M16 6h6"/>',report:'<path d="M5 20V11M12 20V4M19 20V8"/>',alt:'<path d="M12 20V4M7 9l5-5 5 5"/>',speed:'<path d="M4 16a8 8 0 1 1 16 0"/><path d="M12 16l4-5"/>',time:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',score:'<path d="M3 12h4l3-7 4 14 3-7h4"/>',members:'<circle cx="9" cy="8" r="3"/><path d="M3 20a6 6 0 0 1 12 0M16 5a3 3 0 0 1 0 6M18 14a6 6 0 0 1 3 6"/>'};
const icon=(k,s=20)=>`<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICON[k]||ICON.report}</svg>`;
const MICON=['alt','speed','time','score'];

/* ===== 공통 조각 ===== */
const esc=t=>String(t).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const tag=(s,c='')=>`<span class="tag ${c}">${s}</span>`;
const card=(h,b,src)=>`<section class="card"><h3>${h}${src?`<span class="src">${src}</span>`:''}</h3>${b}</section>`;
const grid=(c,...a)=>`<div class="grid ${c}">${a.join('')}</div>`;
const metrics=(a)=>grid('g4',...a.map(([n,v],i)=>`<div class="card metric t${i%4}"><span class="ic">${icon(MICON[i%4],22)}</span><div><small>${n}</small><b>${v}</b></div></div>`));
const kv=(a)=>a.map(([k,v])=>`<div class="kv"><span class="muted">${k}</span><b>${v}</b></div>`).join('');
/* to: 행을 눌렀을 때 실행할 코드를 돌려주는 함수 (i → "go('event',101)") */
const table=(h,rows,to)=>`<div class="table-wrap"><table><thead><tr>${h.map(x=>`<th>${x}</th>`).join('')}</tr></thead><tbody>${rows.map((r,i)=>{const code=typeof to==='function'?to(i):'';return `<tr ${code?`data-go tabindex="0" onclick="${code}" onkeydown="if(event.key==='Enter'){${code}}"`:''}>${r.map(x=>`<td class="${x==='상세 ›'?'go':''}">${x}</td>`).join('')}</tr>`}).join('')}</tbody></table></div>`;
const select=(...a)=>`<select>${a.map(x=>`<option>${x}</option>`).join('')}</select>`;
const act=(s,code,secondary=false)=>`<button class="btn ${secondary?'secondary':''}" onclick="${code}">${s}</button>`;
const flashBox=d=>flash?`<div class="alert ok">${bot(d,44,'happy')}<span><b>${flash}</b></span></div>`:'';

function chart(type='score'){
 const pts=type==='score'?'40,108 65,112 90,102 120,111 150,104 180,110 210,95 240,103 270,98 300,105 330,90 350,25 370,17 390,30 410,94 450,105 490,100 530,107 590,103':'40,110 80,100 120,85 160,90 200,63 240,67 280,48 320,52 360,15 400,40 440,48 480,42 520,55 590,35';
 const col=type==='score'?'#2B5BD7':'#7C5CE0';const h=type==='score'?190:150;
 return `<div class="chart-box" role="img" aria-label="${type==='score'?'이상 점수 변화 (예시)':'센서 값 변화 (예시)'}">
 ${type==='score'?`<span class="chart-flag" style="top:${43/125*100}%">위험 등급 구간</span>`:''}
 <svg class="chart" style="height:${h}px" viewBox="40 0 550 125" preserveAspectRatio="none"><g stroke="#E8EFF9" stroke-width="1.5" vector-effect="non-scaling-stroke">${[20,50,80,110].map(y=>`<path d="M40 ${y}H590" vector-effect="non-scaling-stroke"/>`).join('')}</g>
 ${type==='score'?'<rect x="40" y="0" width="550" height="48" fill="#FFE4EA" opacity=".7"/><path d="M40 48H590" stroke="#E0567A" stroke-width="2" stroke-dasharray="6 5" vector-effect="non-scaling-stroke"/>':''}
 <polygon points="40,125 ${pts} 590,125" fill="${col}" opacity=".08"/><polyline points="${pts}" fill="none" stroke="${col}" stroke-width="3" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/></svg>
 <div class="chart-x"><span>00:00</span><span>01:00</span><span>02:40</span></div></div>`}

function map(){const me=droneOf('DR-01');return `<div class="map"><svg viewBox="0 0 600 260" role="img" aria-label="경로 배치 예시"><rect width="600" height="260" fill="#E6F4EA"/>
 ${[40,140,240,340,440,540].map(x=>`<path d="M${x} 0V260" stroke="#fff" stroke-width="12" stroke-linecap="round"/>`).join('')}${[40,120,200].map(y=>`<path d="M0 ${y}H600" stroke="#fff" stroke-width="12"/>`).join('')}
 <rect x="352" y="52" width="76" height="56" rx="16" fill="#C3E8CB"/><rect x="57" y="132" width="66" height="56" rx="16" fill="#C3E8CB"/><circle cx="520" cy="60" r="26" fill="#CFE6FF"/>
 <path d="M90 210 L140 130 L240 130 L240 40 L340 40 L440 120 L540 180" fill="none" stroke="#9CC0FF" stroke-width="10" stroke-linecap="round" stroke-linejoin="round"/>
 <path d="M90 210 L140 130 L240 130 L240 40 L340 40 L440 120" fill="none" stroke="#2B5BD7" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
 <circle cx="90" cy="210" r="9" fill="#2FB07A" stroke="#fff" stroke-width="3"/>
 <circle cx="340" cy="40" r="20" fill="#E0567A" opacity=".2"/><circle cx="340" cy="40" r="9" fill="#E0567A" stroke="#fff" stroke-width="3"/>
 ${bot(me,58,'sad','x="411" y="78"')}
 <g font-size="12" font-weight="700"><rect x="66" y="224" width="46" height="22" rx="11" fill="#fff"/><text x="89" y="239" text-anchor="middle" fill="#146C43">출발</text>
 <rect x="362" y="18" width="70" height="22" rx="11" fill="#fff"/><text x="397" y="33" text-anchor="middle" fill="#B4234A">이상 위치</text>
 <rect x="472" y="98" width="70" height="22" rx="11" fill="#fff"/><text x="507" y="113" text-anchor="middle" fill="#2B5BD7">현재 위치</text></g>
 <rect x="8" y="6" width="190" height="22" rx="11" fill="#fff" opacity=".9"/><text x="103" y="21" text-anchor="middle" fill="#5A6A86" font-size="11">경로 배치 예시 · 실제 지도 아님</text></svg></div>`}

const droneOf=id=>DRONES.find(x=>x.drone_id===id)||BLUE;
const moodOf=d=>'happy';
const flightOf=id=>FLIGHTS.find(f=>f.flight_id===id);
const eventOf=id=>EVENTS.find(e=>e.event_id===id);
const droneOfEvent=e=>flightOf(e.flight_id).drone_id;
const mmss=s=>`${String(Math.floor(s/60)).padStart(2,'0')}:${String(s%60).padStart(2,'0')}`;
const short=dt=>dt.slice(5).replace('-','/');
const nowStr=()=>{const d=new Date(),p=n=>String(n).padStart(2,'0');return `${d.getFullYear()}-${p(d.getMonth()+1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`};
const levelTag=lv=>tag(LEVEL[lv][0],LEVEL[lv][1]);
const droneCell=(id,label)=>{const d=droneOf(id);return `<span style="display:inline-flex;align-items:center;gap:8px"><span style="background:${d.bg};border-radius:12px;padding:2px 4px;display:inline-flex">${bot(d,36,moodOf(d))}</span>${label}</span>`};
const SENSOR_CMP={GPS_NSats:[['GPS_NSats (위성 수)','12','<b class="danger">3</b>'],['HDOP','0.8','<b class="danger">5.2</b>']],IMU_GyrX:[['IMU_GyrX (rad/s)','0.02','<b class="danger">1.84</b>']],IMU_AccZ:[['IMU_AccZ (m/s²)','-9.8','<b class="danger">-21.4</b>']]};
const eventTable=list=>table(['이벤트 ID','비행 ID','드론','발생 구간','유형','관련 센서','최대 점수','등급','유지보수',''],
 list.map(e=>{const did=droneOfEvent(e);return [e.event_id,e.flight_id,droneCell(did,did),`${mmss(e.start_sec)}~${mmss(e.end_sec)}`,TYPES[e.type_cd],`<code>${e.sensor_column}</code>`,e.max_score.toFixed(1),levelTag(e.level),MAINT.some(m=>m.event_id===e.event_id)?tag('요청됨','blue'):'—','상세 ›']}),
 i=>`go('event',${list[i].event_id})`);
const flightTable=list=>table(['비행 ID','비행명','드론','조종자','시작 시각','비행 시간','이상','분석',''],
 list.map(f=>[f.flight_id,f.flight_name,droneCell(f.drone_id,f.drone_id),f.member_id,short(f.start_dt),mmss(f.duration_sec),f.anomaly_cnt+'건',f.analyzed?tag('분석 완료','blue'):tag('미분석','gray'),'상세 ›']),
 i=>`go('report','${list[i].flight_id}')`);
const maintTable=list=>table(['요청 ID','드론','이벤트','이상 유형','요청 사유','등록일',''],
 list.map(m=>{const e=m.event_id?eventOf(m.event_id):null;const d=droneOf(m.drone_id);return [m.maint_id,droneCell(d.drone_id,d.drone_name),e?e.event_id:'—',e?TYPES[e.type_cd]:'직접 요청',`<span class="ellipsis">${esc(m.req_reason)}</span>`,short(m.reg_dt),'상세 ›']}),
 i=>`go('work',${list[i].maint_id})`);

/* ===== 입력 폼 도우미 ===== */
const val=id=>document.getElementById(id).value.trim();
function setMsg(id,text,ok=false){const el=document.getElementById(id);el.textContent=text;el.className='field-msg'+(text?(ok===true?' ok':ok==='mid'?'':' bad'):'');}

/* ===== 화면 그리기 =====
 * 각 페이지 템플릿이 정의한 pageView() 가 { b: 본문, desc: 설명, action: 오른쪽 위 버튼 } 을 돌려준다.
 * afterRender() 가 있으면 그린 뒤에 호출한다 (대시보드 캐러셀 등). */
function render(){
 if(ADMIN_PAGES.includes(PAGE)&&!isAdmin()){location.replace(ROUTES.dashboard);return;}   // 관리자 화면은 관리자만
 const bare=BARE_PAGES.includes(PAGE);
 document.body.classList.toggle('bare',bare);
 document.getElementById('brand').innerHTML=`${bot(BLUE,40)}<b>MAYDAY</b>`;
 document.getElementById('whoName').textContent=`${ME.member_id} · ${ME.member_name}`;document.getElementById('whoRole').textContent=roleName(ME.role_cd);
 const cur=parent[PAGE]||PAGE;
 document.getElementById('nav').innerHTML=menus.filter(p=>!ADMIN_PAGES.includes(p)||isAdmin()).map(p=>`<button class="${cur===p?'active':''}" ${cur===p?'aria-current="page"':''} onclick="go('${p}')">${icon(p)}${names[p]}</button>`).join('');
 const {b='',desc='',action=''}=pageView();
 document.getElementById('app').innerHTML=bare?b:`<div class="breadcrumb"><span>MAYDAY</span>${parent[PAGE]?`<span>${names[parent[PAGE]]}</span>`:''}<span>${names[PAGE]}</span></div><div class="top"><div><h2>${names[PAGE]}</h2><div class="muted">${desc}</div></div>${action}</div><div class="note"><i>예시</i>화면 설계 시안 · 수치는 예시이고, 카드 오른쪽 위에 그 내용을 가져오는 테이블·컬럼을 적었어요 (최종 ERD 기준)</div>${b}<div class="footer">MAYDAY · UI 설계 초안</div>`;
 if(typeof afterRender==='function')afterRender();
}
