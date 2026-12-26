#version 400 core

// A partir daqui o vertex shader nao faz mais escala e deslocamento a mao,
// como no Sr. Coracao: recebe UMA matriz e multiplica. Toda a composicao
// -- escala, rotacao, translacao, e a ordem entre elas -- foi resolvida na
// CPU, uma vez por quadro, e chega aqui pronta.

layout(location = 0) in vec4 vPosition;
layout(location = 1) in vec4 vColors;

uniform mat4 u_modelo;

out vec4 v2fcolor;

void main() {
    gl_Position = u_modelo * vPosition;
    v2fcolor = vColors;
}
