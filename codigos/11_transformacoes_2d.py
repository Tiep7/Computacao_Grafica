"""
Transformacoes 2D: uma matriz no lugar de tres uniformes.

Quadrado esta centrado em (0.3, 0.3), fora da origem, de proposito: escala
e rotacao sao realizadas em relacao a origem.
Os modos 2 e 3 diferem apenas pela ordem das duas translacoes.

MCCC007-23 - Computacao Grafica - UFABC

Executar: python 11_transformacoes_2d.py
Teclas:   1 orbita | 2 giro no centro | 3 ordem trocada | 4 escala
          R deixa rastro | ESPACO congela | ESC sai
"""
import sys
from pathlib import Path

import glfw
import glm
import moderngl
import numpy as np

SHADERS = Path(__file__).parent / "shaders"

LADO = 1000
FUNDO = (0.10, 0.11, 0.13, 1.0)

CENTRO = glm.vec3(0.3, 0.3, 0.0)   # centro do quadrado
EIXO_Z = glm.vec3(0.0, 0.0, 1.0)
EIXO_Y = glm.vec3(0.0, 1.0, 0.0)
EIXO_X = glm.vec3(1.0, 0.0, 0.0)
MEIO_LADO = 0.2

VEL_ANGULAR = 1.2          # radianos por segundo
VEL_ESCALA = 0.35          # ciclos por segundo da pulsacao

I = glm.mat4(1.0)          # identidade


# --------------------------------------------------------- os quatro modos
# Cada funcao devolve a matriz de modelo no instante t. O produto le-se da
# direita para a esquerda: a matriz mais a direita e aplicada primeiro.

def orbita(t):
    """R: rotacao em torno da origem. O quadrado gira em torno dela, e nao
    em torno do proprio centro."""
    return glm.rotate(I, VEL_ANGULAR * t, EIXO_Z)


def giro_no_centro(t):
    """T(c) R T(-c): leva o centro a origem, gira e devolve o centro."""
    return (glm.translate(I, CENTRO)
            * glm.rotate(I, VEL_ANGULAR * t, EIXO_Y)
            * glm.translate(I, -CENTRO))


def ordem_trocada(t):
    """T(-c) R T(c): o modo anterior com as translacoes trocadas. O centro
    percorre uma circunferencia de raio 2|c| = 0.85 centrada em -c."""
    return (glm.translate(I, -CENTRO)
            * glm.rotate(I, VEL_ANGULAR * t, EIXO_Z)
            * glm.translate(I, CENTRO))


def escala_pulsante(t):
    """S: escala uniforme em relacao a origem, com fator entre 0.6 e 1.1.
    O quadrado muda de tamanho e tambem se aproxima e se afasta da origem."""
    k = 0.6 + 0.25 * (1.0 + np.sin(2.0 * np.pi * VEL_ESCALA * t))
    return glm.scale(I, glm.vec3(k, k, 1.0))
def escala_pulsante_centrada(t):
    k = 0.6 + 0.25 * (0.52 + np.sin(2.0 * np.pi * VEL_ESCALA * t))
    return (glm.translate(I, CENTRO)
            * glm.scale(I, glm.vec3(k, k, 1.0))
            * glm.translate(I, -CENTRO))
def escala_pulsante_lateral(t):
    """S: escala uniforme em relacao a origem, com fator entre 0.6 e 1.1.
    O quadrado muda de tamanho e tambem se aproxima e se afasta da origem."""
    k = 0.6 + 0.25 * (1.0 + np.sin(2.0 * np.pi * VEL_ESCALA * t))
    return glm.scale(I, glm.vec3(k, 1.0, 1.0))
MODOS = [
    ("orbita: R", orbita),
    ("giro no centro: T(c) R T(-c)", giro_no_centro),
    ("ordem trocada: T(-c) R T(c)", ordem_trocada),
    ("escala: S", escala_pulsante),
    ("escala: S1.1", escala_pulsante_centrada),
    ("escala: s1.2", escala_pulsante_lateral),
]


# ------------------------------------------------------------ geometria

cx, cy = float(CENTRO.x), float(CENTRO.y)
QUADRADO = np.array([
    cx - MEIO_LADO, cy - MEIO_LADO, 0.0, 1.0,   1.0, 0.2, 0.2, 1.0,
    cx + MEIO_LADO, cy - MEIO_LADO, 0.0, 1.0,   0.2, 1.0, 0.2, 1.0,
    cx + MEIO_LADO, cy + MEIO_LADO, 0.0, 1.0,   0.2, 0.4, 1.0, 1.0,
    cx - MEIO_LADO, cy + MEIO_LADO, 0.0, 1.0,   1.0, 0.9, 0.2, 1.0,
], dtype='f4')

TRIANGULOS = np.array([0, 1, 2,  2, 3, 0], dtype='u4')
CONTORNO = np.array([0, 1, 2, 3], dtype='u4')

EIXOS = np.array([
    -1.0,  0.0, 0.0, 1.0,   0.8, 0.3, 0.3, 1.0,
     1.0,  0.0, 0.0, 1.0,   0.8, 0.3, 0.3, 1.0,
     0.0, -1.0, 0.0, 1.0,   0.3, 0.8, 0.3, 1.0,
     0.0,  1.0, 0.0, 1.0,   0.3, 0.8, 0.3, 1.0,
], dtype='f4')


# ------------------------------------------------------------ inicializacao

def erro_glfw(codigo, descricao):
    """Imprime em stderr o codigo e a descricao de qualquer erro do GLFW."""
    print(f"GLFW [{codigo}]: {descricao}", file=sys.stderr)


glfw.set_error_callback(erro_glfw)   # antes de glfw.init(), de proposito

if not glfw.init():
    sys.exit("FALHA: glfw nao inicializou")

glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 4)
glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 0)
glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
glfw.window_hint(glfw.OPENGL_FORWARD_COMPAT, glfw.TRUE)
# Sem a dica acima, o macOS recusa qualquer contexto 3.2+ e
# create_window devolve None. E inofensiva no Windows e no Linux.
glfw.window_hint(glfw.SAMPLES, 4)
glfw.window_hint(glfw.RESIZABLE, False)

janela = glfw.create_window(LADO, LADO, "Transformacoes 2D", None, None)
if not janela:
    glfw.terminate()
    sys.exit("FALHA: nao foi possivel criar a janela")

glfw.make_context_current(janela)
glfw.swap_interval(1)
ctx = moderngl.create_context()

prog = ctx.program(
    vertex_shader=(SHADERS / "transformacoes.vert").read_text(encoding="utf-8"),
    fragment_shader=(SHADERS / "basico.frag").read_text(encoding="utf-8"),
)

vbo = ctx.buffer(QUADRADO.tobytes())
ebo_cheio = ctx.buffer(TRIANGULOS.tobytes())
ebo_borda = ctx.buffer(CONTORNO.tobytes())
vbo_eixos = ctx.buffer(EIXOS.tobytes())

vao_cheio = ctx.vertex_array(
    prog, [(vbo, '4f 4f', 'vPosition', 'vColors')], index_buffer=ebo_cheio)
vao_borda = ctx.vertex_array(
    prog, [(vbo, '4f 4f', 'vPosition', 'vColors')], index_buffer=ebo_borda)
vao_eixos = ctx.vertex_array(
    prog, [(vbo_eixos, '4f 4f', 'vPosition', 'vColors')])


modo = 0
rastro = False
parado = False


def tecla(window, key, scancode, action, mods):
    global modo, rastro, parado
    if action != glfw.PRESS:
        return
    if key == glfw.KEY_ESCAPE:
        glfw.set_window_should_close(window, True)
    elif key in (glfw.KEY_1, glfw.KEY_2, glfw.KEY_3, glfw.KEY_4, glfw.KEY_5, glfw.KEY_6):
        modo = key - glfw.KEY_1
    elif key == glfw.KEY_R:
        rastro = not rastro
    elif key == glfw.KEY_SPACE:
        parado = not parado


glfw.set_key_callback(janela, tecla)

print("1 orbita | 2 giro no centro | 3 ordem trocada | 4 escala")
print("R rastro | ESPACO congela | ESC sai")

# --------------------------------------------------------- laco principal

fase = 0.0
instante_anterior = glfw.get_time()

while not glfw.window_should_close(janela):
    agora = glfw.get_time()
    dt = agora - instante_anterior
    instante_anterior = agora
    if not parado:
        fase += dt

    # Sem a limpeza, os quadros se sobrepoem e fica o rastro do movimento.
    if not rastro:
        ctx.clear(*FUNDO)

    # Referencias, sem transformacao: os eixos e o contorno do quadrado.
    prog['u_modelo'].write(I.to_bytes())      # to_bytes(): ordem por colunas
    vao_eixos.render(moderngl.LINES)
    vao_borda.render(moderngl.LINE_LOOP)

    # O quadrado, com a matriz de modelo do modo atual.
    nome, funcao = MODOS[modo]
    prog['u_modelo'].write(funcao(fase).to_bytes())
    vao_cheio.render(moderngl.TRIANGLES)

    glfw.swap_buffers(janela)
    glfw.poll_events()

    glfw.set_window_title(
        janela,
        f"[{modo + 1}] {nome}"
        f"{' - rastro' if rastro else ''}"
        f"{' - parado' if parado else ''}")

for recurso in (vao_cheio, vao_borda, vao_eixos,
                ebo_cheio, ebo_borda, vbo, vbo_eixos, prog):
    recurso.release()
glfw.terminate()
print("Execucao finalizada.")