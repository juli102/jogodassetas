# 🏹 Setas — Jogo de Quebra-cabeça

Um quebra-cabeça feito em **Python + Pygame**. O tabuleiro está cheio de setas, e o seu objetivo é tirar todas elas, uma por uma, na ordem certa. Quando a última seta sai, aparece a imagem escondida da fase.

<p align="center">
  <img src="imagens/menu.png" alt="Menu de fases do jogo Setas" width="320">
</p>

## 🎮 Como jogar

- **Clique em uma seta** e ela desliza na direção para onde aponta.
- Se o caminho até a borda estiver **livre**, a seta sai do tabuleiro.
- Se ela **bater em outra seta**, volta para o lugar e você perde uma 💧 gota d'água.
- Você tem **3 gotas por fase**. Se elas acabarem, é preciso recomeçar.
- Tire **todas as setas** para completar a fase e liberar a próxima.

Pense antes de clicar: cada seta precisa ter o caminho livre para sair!

## ✨ Recursos

- **15 fases** com dificuldade crescente: Fácil, Médio, Difícil e Hard.
- Cada fase forma uma imagem: Coração, Diamante, Estrela, Casa, Peixe, Lua, Árvore, Cogumelo, Gato, Troféu, Ampulheta, Flor, Coroa, Foguete e Âncora.
- As fases são geradas por um algoritmo que **garante que sempre existe uma solução**.
- 💡 **Botão de dica**: destaca uma seta que pode sair.
- ▦ **Grade**: mostra ou esconde as linhas do tabuleiro.
- 🎨 **3 temas de cores** (claro, escuro e verde) pensados para o conforto visual.
- 💾 **Progresso salvo** automaticamente: as fases liberadas e o tema escolhido ficam guardados.

## 🚀 Como rodar

Você precisa ter o [Python 3](https://www.python.org/downloads/) instalado.

```bash
# 1. Clone o repositório
git clone https://github.com/juli102/jogodassetas.git
cd jogodassetas

# 2. Instale o pygame
python -m pip install pygame

# 3. Rode o jogo
python jogo_setas.py
```

## ⌨️ Controles

| Ação | Como fazer |
|------|------------|
| Mover uma seta | Clique nela |
| Voltar ao menu | Botão ← ou tecla `Esc` |
| Recomeçar a fase | Botão ↻ |
| Trocar o tema | Botão de cores (canto superior direito) |
| Pedir dica | Botão 💡 |
| Mostrar grade | Botão de grade |

## 🧪 Testar as fases

Para conferir se todas as fases foram geradas corretamente e têm solução:

```bash
python jogo_setas.py --testar
```

## 🛠️ Feito com

- [Python 3](https://www.python.org/)
- [Pygame](https://www.pygame.org/)
