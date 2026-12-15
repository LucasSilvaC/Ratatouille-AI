/* Cozinha viva da abertura e do encerramento. Um shader divide a foto pela luz original da parede e
   multiplica pela mesma luz deslocada pelo vento: as sombras andam e os azulejos ficam no lugar.
   Sem WebGL ou com movimento reduzido, permanece a foto estática do CSS. */
window.Cozinha = (() => {
  const VERTICE = `attribute vec2 p; varying vec2 uv;
    void main() {
      // A foto 3:2 cobre o palco 16:9 alinhada pela base.
      uv = vec2(p.x * 0.5 + 0.5, mix(200.0 / 1280.0, 1.0, 0.5 - p.y * 0.5));
      gl_Position = vec4(p, 0.0, 1.0);
    }`;
  const FRAGMENTO = `precision highp float;
    varying vec2 uv;
    uniform sampler2D foto, mapa;
    uniform float t;

    float acaso(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
    float ruido(vec2 p) {
      vec2 i = floor(p), f = fract(p);
      f = f * f * (3.0 - 2.0 * f);
      return mix(mix(acaso(i), acaso(i + vec2(1, 0)), f.x),
                 mix(acaso(i + vec2(0, 1)), acaso(i + vec2(1, 1)), f.x), f.y);
    }
    // Grãos de poeira: um por célula, cada um com órbita e brilho próprios.
    float poeira(vec2 p, float escala, float vel) {
      p = p * escala + vec2(t * vel, -t * vel * 0.45);
      vec2 c = floor(p);
      float a = acaso(c);
      vec2 o = 0.5 + 0.3 * vec2(sin(t * (0.3 + a) + a * 40.0), cos(t * (0.25 + a * 0.6) + a * 70.0));
      float brilho = 0.45 + 0.55 * sin(t * (0.6 + a * 1.4) + a * 90.0);
      return smoothstep(0.045 + a * 0.035, 0.0, length(fract(p) - o)) * step(0.5, a) * max(brilho, 0.0);
    }

    void main() {
      vec3 m = texture2D(mapa, uv).rgb;
      float rajada = 0.6 + 0.4 * sin(t * 0.37) * sin(t * 0.23 + 1.0);

      // Folhagem e jardim: a própria imagem ondula um pouco.
      vec2 folha = vec2(sin(t * 1.5 + uv.y * 16.0 + uv.x * 9.0), 0.6 * sin(t * 1.9 + uv.x * 22.0));
      vec3 cor = texture2D(foto, uv + folha * 0.0034 * m.b * rajada).rgb;

      // Sombras na parede.
      vec2 vento = vec2(sin(t * 0.95 + uv.y * 7.0) + 0.45 * sin(t * 2.1 + uv.x * 15.0 + uv.y * 9.0),
                        0.75 * sin(t * 0.8 + uv.x * 8.0) + 0.3 * cos(t * 1.8 + uv.y * 14.0));
      float antes = texture2D(mapa, uv).r;
      float agora = texture2D(mapa, uv + vento * 0.0125 * m.g * rajada).r;
      cor *= pow(vec3(clamp(agora / max(antes, 0.05), 0.62, 1.42)), vec3(0.68, 1.14, 1.58)); // cor medida na foto
      cor /= max(1.0, max(cor.r, max(cor.g, cor.b))); // claro demais mantém o matiz

      // Copa de árvore lá fora: manchas largas de luz passando pela parede e pela bancada.
      float direita = smoothstep(0.13, 0.3, uv.x);
      vec2 q = vec2(uv.x * 7.0 + uv.y * 3.0, uv.y * 5.5 - uv.x * 2.0);
      q += 0.35 * vec2(sin(t * 0.7), cos(t * 0.55));
      float copa = ruido(q + vec2(t * 0.11, t * 0.05)) * 0.65 + ruido(q * 2.1 - vec2(t * 0.13, 0.0)) * 0.35;
      cor *= 1.0 + vec3(0.17, 0.19, 0.2) * (smoothstep(0.32, 0.68, copa) - 0.55) * direita;

      // Feixes de sol saindo da janela, com poeira dentro.
      float eixo = uv.y - uv.x * 0.62;
      float feixe = ruido(vec2(eixo * 9.0 + t * 0.07, t * 0.12)) * ruido(vec2(eixo * 21.0 - t * 0.05, 4.0));
      feixe = smoothstep(0.12, 0.6, feixe) * smoothstep(0.95, 0.1, uv.x) * smoothstep(0.06, 0.2, uv.x);
      cor += vec3(1.0, 0.78, 0.42) * feixe * 0.2;
      vec2 r = vec2(uv.x * 1.5, uv.y);
      float graos = poeira(r, 9.0, 0.10) + 0.7 * poeira(r + 3.7, 15.0, 0.16) + 0.5 * poeira(r + 8.1, 24.0, 0.2);
      cor += vec3(1.0, 0.9, 0.66) * graos * (0.35 + feixe) * smoothstep(1.1, 0.2, uv.x);

      gl_FragColor = vec4(cor, 1.0);
    }`;

  const imagem = async (src) => {
    const i = new Image();
    i.src = src;
    await i.decode();
    return i;
  };

  async function iniciar(tela) {
    const gl = tela.getContext("webgl", { alpha: false, antialias: false });
    if (!gl || !window.COZINHA) throw new Error("WebGL indisponível para a cozinha");
    const [foto, mapa] = await Promise.all([imagem(COZINHA.foto), imagem(COZINHA.mapa)]);
    const prog = gl.createProgram();
    [
      [gl.VERTEX_SHADER, VERTICE],
      [gl.FRAGMENT_SHADER, FRAGMENTO],
    ].forEach(([tipo, fonte]) => {
      const s = gl.createShader(tipo);
      gl.shaderSource(s, fonte);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(prog, s);
    });
    gl.linkProgram(prog);
    gl.useProgram(prog);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(gl.getAttribLocation(prog, "p"), 2, gl.FLOAT, false, 0, 0);
    [foto, mapa].forEach((img, i) => {
      gl.activeTexture(gl.TEXTURE0 + i);
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, img);
      [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T].forEach((w) =>
        gl.texParameteri(gl.TEXTURE_2D, w, gl.CLAMP_TO_EDGE),
      );
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.uniform1i(gl.getUniformLocation(prog, i ? "mapa" : "foto"), i);
    });
    const tempo = gl.getUniformLocation(prog, "t");

    let pedido = 0;
    let relogio = 8;
    let ultimo = 0;
    const desenhar = () => {
      gl.viewport(0, 0, tela.width, tela.height);
      gl.uniform1f(tempo, relogio);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    };
    const laco = (agora) => {
      pedido = requestAnimationFrame(laco);
      relogio += Math.min(0.05, (agora - ultimo) / 1000);
      ultimo = agora;
      desenhar();
    };
    desenhar();
    tela.parentElement.classList.add("viva");
    return {
      /** Só gasta GPU quando a cozinha está em cena. */
      rodar(sim) {
        cancelAnimationFrame(pedido);
        pedido = 0;
        if (!sim) return;
        ultimo = performance.now();
        pedido = requestAnimationFrame(laco);
      },
    };
  }
  return { iniciar };
})();
