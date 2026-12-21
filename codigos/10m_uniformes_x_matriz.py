"""
Uniformes de matriz: a mesma escala e o mesmo deslocamento,
escritos de duas formas.

O quadrado colorido usa o shader do Acerte o Alvo, que recebe
u_escala e u_deslocamento e faz a conta componente a componente.
O contorno branco usa o shader com uma unica matriz de modelo,
M = T(d) S(s), montada com o PyGLM. As duas formas fazem a mesma
conta, e o contorno coincide com o quadrado.

MCCC007-23 - Computacao Grafica - UFABC

Executar: python 10m_uniformes_x_matriz.py
Teclas:   setas deslocam | + e - escalam | ESC sai
"""
import sys
from pathlib import Path

import glfw
import glm
import moderngl
import numpy as np

SHADERS = Path(__file__).parent / "shaders"

LADO = 700
FUNDO = (0.10, 0.11, 0.13, 1.0)

VEL_DESLOCAMENTO = 0.6     # unidades do NDC por segundo
VEL_ESCALA = 0.5           # aumento da escala por segundo
ESCALA_MINIMA = 0.05

I = glm.mat4(1.0)          # identidade


def ler(nome):
    return (SHADERS / nome).read_text(encoding="utf-8")


# ---------------------------------------------------- geometria
# Quadrado unitario centrado na origem: x, y, z, w e r, g, b, a.

QUADRADO = np.array([
    -0.5, -0.5, 0.0, 1.0,   1.0, 0.2, 0.2, 1.0,
     0.5, -0.5, 0.0, 1.0,   0.2, 1.0, 0.2, 1.0,
     0.5,  0.5, 0.0, 1.0,   0.2, 0.4, 1.0, 1.0,
    -0.5,  0.5, 0.0, 1.0,   1.0, 0.9, 0.2, 1.0,
], dtype='f4')

TRIANGULOS = np.array([0, 1, 2,  2, 3, 0], dtype='u4')

# Os mesmos quatro vertices, em branco, para o contorno.
CONTORNO = np.array([
    -0.5, -0.5, 0.0, 1.0,   1.0, 1.0, 1.0, 1.0,
     0.5, -0.5, 0.0, 1.0,   1.0, 1.0, 1.0, 1.0,
     0.5,  0.5, 0.0, 1.0,   1.0, 1.0, 1.0, 1.0,
    -0.5,  0.5, 0.0, 1.0,   1.0, 1.0, 1.0, 1.0,
], dtype='f4')


# ------------------------------------------------ inicializacao

def erro_glfw(codigo, descricao):
    """Imprime em stderr o codigo e a descricao do erro."""
    print(f"GLFW [{codigo}]: {descricao}", file=sys.stderr)


glfw.set_error_callback(erro_glfw)   # antes de glfw.init()

if not glfw.init():
    sys.exit("FALHA: glfw nao inicializou")

glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 4)
glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 0)
glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
glfw.window_hint(glfw.OPENGL_FORWARD_COMPAT, glfw.TRUE)
# Sem a dica acima, o macOS recusa qualquer contexto 3.2+.
glfw.window_hint(glfw.SAMPLES, 4)
glfw.window_hint(glfw.RESIZABLE, False)

janela = glfw.create_window(LADO, LADO, "Uniformes x matriz",
                            None, None)
if not janela:
    glfw.terminate()
    sys.exit("FALHA: nao foi possivel criar a janela")

glfw.make_context_current(janela)
glfw.swap_interval(1)
ctx = moderngl.create_context()

# Dois programas, o mesmo fragment shader; muda o vertex shader.
prog_uniformes = ctx.program(
    vertex_shader=ler("acerte_o_alvo.vert"),
    fragment_shader=ler("basico.frag"))
prog_matriz = ctx.program(
    vertex_shader=ler("transformacoes.vert"),
    fragment_shader=ler("basico.frag"))

vbo = ctx.buffer(QUADRADO.tobytes())
ebo = ctx.buffer(TRIANGULOS.tobytes())
vbo_contorno = ctx.buffer(CONTORNO.tobytes())

vao_uniformes = ctx.vertex_array(
    prog_uniformes, [(vbo, '4f 4f', 'vPosition', 'vColors')],
    index_buffer=ebo)
vao_matriz = ctx.vertex_array(
    prog_matriz,
    [(vbo_contorno, '4f 4f', 'vPosition', 'vColors')])

escala = 0.4
deslocamento = [0.0, 0.0]


def tecla(window, key, scancode, action, mods):
    if action == glfw.PRESS and key == glfw.KEY_ESCAPE:
        glfw.set_window_should_close(window, True)


glfw.set_key_callback(janela, tecla)


def apertada(*teclas):
    """1.0 se alguma das teclas esta pressionada; senao, 0.0."""
    return float(any(glfw.get_key(janela, k) == glfw.PRESS
                     for k in teclas))


print("setas deslocam | + e - escalam | ESC sai")

# ----------------------------------------------- laco principal

instante_anterior = glfw.get_time()

while not glfw.window_should_close(janela):
    agora = glfw.get_time()
    dt = agora - instante_anterior
    instante_anterior = agora

    # Teclas mantidas pressionadas: lidas a cada quadro.
    dx = apertada(glfw.KEY_RIGHT) - apertada(glfw.KEY_LEFT)
    dy = apertada(glfw.KEY_UP) - apertada(glfw.KEY_DOWN)
    ds = (apertada(glfw.KEY_EQUAL, glfw.KEY_KP_ADD)
          - apertada(glfw.KEY_MINUS, glfw.KEY_KP_SUBTRACT))
    deslocamento[0] += VEL_DESLOCAMENTO * dx * dt
    deslocamento[1] += VEL_DESLOCAMENTO * dy * dt
    escala = max(ESCALA_MINIMA, escala + VEL_ESCALA * ds * dt)

    ctx.clear(*FUNDO)

    # 1. Como no Acerte o Alvo: dois uniformes, conta no shader.
    #    float e vec2: .value recebe numeros Python.
    prog_uniformes['u_escala'].value = escala
    prog_uniformes['u_deslocamento'].value = tuple(deslocamento)
    vao_uniformes.render(moderngl.TRIANGLES)

    # 2. Com matriz: a composicao T(d) S(s) e feita aqui, na CPU.
    #    mat4: .write recebe os 64 bytes, ja por colunas.
    d = glm.vec3(deslocamento[0], deslocamento[1], 0.0)
    T = glm.translate(I, d)
    S = glm.scale(I, glm.vec3(escala, escala, 1.0))
    M = T * S
    prog_matriz['u_modelo'].write(M.to_bytes())
    vao_matriz.render(moderngl.LINE_LOOP)

    glfw.swap_buffers(janela)
    glfw.poll_events()

    glfw.set_window_title(
        janela,
        f"escala {escala:.2f} | "
        f"d = ({deslocamento[0]:+.2f}, {deslocamento[1]:+.2f})")

for recurso in (vao_uniformes, vao_matriz, vbo, ebo, vbo_contorno,
                prog_uniformes, prog_matriz):
    recurso.release()
glfw.terminate()
print("Execucao finalizada.")
