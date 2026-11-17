/* phone3d.js — 3D-телефон для сцен feature-motion: корпус из GLB рисует three.js, экран — обычный HTML кита,
   натянутый на экран модели перспективным преобразованием (matrix3d) в каждом кадре. Интерфейс остаётся резким
   и анимируется как обычно (M.tap, M.type, переходы), а телефон поворачивается, наклоняется и едет в 3D.

   Подключение (после motion.js и three.bundle.js):
     <div id="p3layer" class="layer"></div>                       — слой для холста и экрана
     <div id="p3screen"> …интерфейс 440×956… </div>                 — экран: обычная разметка, внутри слоя
     await P3.init({glb: '../kit/assets/iphone17_pro_max.glb', layer: $('#p3layer'), screen: $('#p3screen'), color: 'orange'});
     tl.to(P3.s, {ry: 18, rx: -6, duration: 1.2, ease: E.move}, 0.4);   — поворот твинами на M.tl
     M.done(0); P3.attach();                                         — после M.done / M.syncDone

   Состояние P3.s: x, y — центр телефона в px сцены; h — высота телефона в px; rx, ry, rz — наклон, поворот, крен (°).
   Свет студийный и постоянный: ничего не включается и не мигает, живость дают повороты (правила разбора AKMN).
   Модель: «iPhone 17 Pro Max» — Taufiq K, Sketchfab, CC BY 4.0: при публикации ролика указать автора в описании. */
(function () {
  const PT_W = 440, PT_H = 956, RADIUS = 62;          // экран iPhone 17 Pro Max в точках и скругление углов
  const COLORS = { orange: 0xc9662a, silver: 0xd8d8dc, deepblue: 0x2c3a52, black: 0x1d1d20, white: 0xf2f2f2 };
  const LIGHT = { exposure: 1.0, env: 0.75,
    key: { color: 0xffffff, i: 1.6, dir: [-0.6, 0.9, 1.0] }, top: { color: 0xffffff, i: 0.5, dir: [0.1, 1.0, 0.2] },
    rim: { color: 0xdfe6ff, i: 1.4, dir: [0.8, 0.3, -0.9] } };
  const S = { x: 960, y: 540, h: 820, rx: 0, ry: 0, rz: 0 };
  const P3 = window.P3 = { s: S, LIGHT, COLORS };
  let T, renderer, scene, cam, pivot, canvas, screenEl, layerEl, corners = [], normalLocal, stageW, stageH;

  const xhr = url => new Promise((res, rej) => { const x = new XMLHttpRequest(); x.open('GET', url); x.responseType = 'arraybuffer';
    x.onload = () => (x.status === 0 || x.status === 200) ? res(x.response) : rej(new Error('GLB ' + x.status)); x.onerror = () => rej(new Error('GLB load')); x.send(); });

  P3.init = async ({ glb, layer, screen, color = 'orange', fov = 18 }) => {
    T = window.THREE; layerEl = layer; screenEl = screen;
    const stage = document.getElementById('stage'); stageW = stage.offsetWidth; stageH = stage.offsetHeight;
    canvas = document.createElement('canvas'); canvas.className = 'p3-canvas';
    Object.assign(canvas.style, { position: 'absolute', left: 0, top: 0, width: stageW + 'px', height: stageH + 'px' });
    layer.insertBefore(canvas, layer.firstChild);
    Object.assign(screen.style, { position: 'absolute', left: 0, top: 0, width: PT_W + 'px', height: PT_H + 'px',
      transformOrigin: '0 0', borderRadius: RADIUS + 'px', overflow: 'hidden', backfaceVisibility: 'hidden' });
    if (!screen.querySelector('.p3-island')) {                     // Dynamic Island поверх интерфейса
      const isl = document.createElement('div'); isl.className = 'p3-island';
      Object.assign(isl.style, { position: 'absolute', left: (PT_W - 126) / 2 + 'px', top: '11px', width: '126px', height: '37px',
        borderRadius: '19px', background: '#000', zIndex: 99 });
      screen.appendChild(isl);
    }
    renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: true, premultipliedAlpha: true, preserveDrawingBuffer: true });
    renderer.setPixelRatio(window.devicePixelRatio || 1); renderer.setSize(stageW, stageH, false); renderer.setClearColor(0, 0);
    renderer.outputColorSpace = T.SRGBColorSpace; renderer.toneMapping = T.ACESFilmicToneMapping; renderer.toneMappingExposure = LIGHT.exposure;
    scene = new T.Scene();
    const pm = new T.PMREMGenerator(renderer); scene.environment = pm.fromScene(new T.RoomEnvironment(), 0.04).texture;
    scene.environmentIntensity = LIGHT.env;
    for (const k of ['key', 'top', 'rim']) { const L = LIGHT[k], d = new T.DirectionalLight(L.color, L.i); d.position.set(...L.dir); scene.add(d); }
    cam = new T.PerspectiveCamera(fov, stageW / stageH, 0.01, 50); cam.position.set(0, 0, 2); cam.lookAt(0, 0, 0);

    const gltf = await new Promise(async (res, rej) => new T.GLTFLoader().parse(await xhr(glb), '', res, rej));
    const model = gltf.scene; model.updateMatrixWorld(true);
    const box = new T.Box3().setFromObject(model), c = box.getCenter(new T.Vector3());
    model.position.sub(c);                                         // центр телефона — в начале координат
    const turn = new T.Group(); turn.rotation.y = Math.PI; turn.add(model);   // экран модели смотрит в −z → к камере
    pivot = new T.Group(); pivot.add(turn); scene.add(pivot);
    P3.height = box.max.y - box.min.y;
    const tint = new T.Color(COLORS[color] ?? color);
    let screenMesh = null;
    model.traverse(o => {
      if (!o.isMesh) return; const n = o.material && o.material.name || '';
      if (/Screen|2112|Lens2/.test(n)) { if (/Screen/.test(n)) screenMesh = o; o.visible = false; }   // экран и остров рисует HTML
      if (/^17ProMax_color$|^17ProMax_color3$/.test(n)) { o.material = o.material.clone(); o.material.color = tint.clone();
        o.material.metalness = 0.65; o.material.roughness = 0.32; }                  // рамка и плато камер — анодированный металл
      if (/^17ProMax_color2$/.test(n)) { o.material = o.material.clone(); o.material.color = tint.clone().lerp(new T.Color(0xffffff), 0.12);
        o.material.metalness = 0.2; o.material.roughness = 0.55; }                    // матовая стеклянная вставка — в тон корпусу
    });
    pivot.updateMatrixWorld(true);
    const sb = new T.Box3().setFromObject(screenMesh);             // углы экрана в мире → в системе pivot
    const inv = new T.Matrix4().copy(pivot.matrixWorld).invert(), zf = sb.max.z;
    corners = [[sb.min.x, sb.max.y], [sb.max.x, sb.max.y], [sb.min.x, sb.min.y], [sb.max.x, sb.min.y]]
      .map(([x, y]) => new T.Vector3(x, y, zf).applyMatrix4(inv));
    normalLocal = new T.Vector3(0, 0, 1);
    P3.render();
  };

  function homography(src, dst) {                                  // 4 точки → матрица 3×3 (h33 = 1)
    const A = [], b = [];
    for (let i = 0; i < 4; i++) { const [x, y] = src[i], [u, v] = dst[i];
      A.push([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.push(u); A.push([0, 0, 0, x, y, 1, -v * x, -v * y]); b.push(v); }
    for (let c = 0; c < 8; c++) { let p = c; for (let r = c + 1; r < 8; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r;
      [A[c], A[p]] = [A[p], A[c]]; [b[c], b[p]] = [b[p], b[c]];
      for (let r = 0; r < 8; r++) if (r !== c) { const f = A[r][c] / A[c][c]; for (let k = c; k < 8; k++) A[r][k] -= f * A[c][k]; b[r] -= f * b[c]; } }
    return b.map((v, i) => v / A[i][i]);
  }

  P3.render = () => {
    if (!renderer) return;
    const visH = 2 * cam.position.z * Math.tan(T.MathUtils.degToRad(cam.fov / 2)), ppu = stageH / visH;   // px на единицу мира
    const k = S.h / ppu / P3.height;
    pivot.scale.setScalar(k);
    pivot.position.set((S.x - stageW / 2) / ppu, -(S.y - stageH / 2) / ppu, 0);
    pivot.rotation.set(T.MathUtils.degToRad(S.rx), T.MathUtils.degToRad(S.ry), T.MathUtils.degToRad(S.rz), 'YXZ');
    pivot.updateMatrixWorld(true); renderer.render(scene, cam);
    const pts = corners.map(c => { const p = c.clone().applyMatrix4(pivot.matrixWorld).project(cam);
      return [(p.x + 1) / 2 * stageW, (1 - p.y) / 2 * stageH]; });
    const n = normalLocal.clone().transformDirection(pivot.matrixWorld), center = new T.Vector3().setFromMatrixPosition(pivot.matrixWorld);
    const facing = n.dot(cam.position.clone().sub(center)) > 0;
    const h = homography([[0, 0], [PT_W, 0], [0, PT_H], [PT_W, PT_H]], pts);
    screenEl.style.transform = `matrix3d(${h[0]},${h[3]},0,${h[6]},${h[1]},${h[4]},0,${h[7]},0,0,1,0,${h[2]},${h[5]},0,1)`;
    screenEl.style.visibility = facing ? 'visible' : 'hidden';
  };

  P3.attach = () => { const seek0 = window.__seek; window.__seek = t => { seek0(t); P3.render(); }; window.__seek(0); };
})();
