# Guia Completo - AutoSub Pro

## 1. Instalação (Primeira Vez)

### Passo 1: Instalar FFmpeg
```bash
winget install ffmpeg
```
Reinicie o terminal após instalar.

### Passo 2: Instalar Dependências
Dê duplo-clique em `instalar.bat` ou execute:
```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python -m spacy download pt_core_news_sm
```

---

## 2. Usando o Programa

### Abrir a Interface
Dê duplo-clique em `AutoSub_Pro.bat`

### Configurações Básicas

| Opção | Descrição |
|-------|-----------|
| **Language** | Idioma do áudio (Portuguese, English, etc.) |
| **AI Model** | Tiny=rápido, Medium=preciso |
| **NLP** | Deixe ativado para detectar palavras importantes |

### Configurações de Retention

| Opção | Descrição |
|-------|-----------|
| **Style Preset** | TikTok Viral (1-2 palavras), YouTube Shorts (2-3), etc. |
| **Max words** | Quantas palavras por legenda |
| **Sensitivity** | Quanto o programa destaca palavras (Low/Medium/High) |

### Processar
1. Clique em **Browse Files**
2. Selecione seu vídeo
3. Clique em **Process Video**
4. Aguarde (primeira vez demora mais para baixar o modelo)

---

## 3. Arquivos Gerados

Após processar, você terá estes arquivos na mesma pasta do vídeo:

| Arquivo | Para que serve |
|---------|----------------|
| `video.srt` | Legenda básica (funciona em qualquer player) |
| `video_styled.srt` | Legenda com metadados de cor/animação |
| `video_keywords.txt` | Lista de palavras destacadas |
| `video_report.json` | Estatísticas e score de retenção |
| `video_davinci.edl` | Marcadores para DaVinci Resolve |
| `video_capcut.json` | Para importar no CapCut |
| `video.ass` | Legenda com estilos (VLC, alguns editores) |

---

## 4. Usando no DaVinci Resolve

### Método 1: Importar SRT (Mais Simples)

1. Abra o DaVinci Resolve
2. Vá em **File → Import → Subtitle**
3. Selecione o arquivo `.srt`
4. A legenda aparece na timeline como uma faixa

### Método 2: Converter para Texto Editável

1. Após importar o SRT, clique com botão direito na faixa de legenda
2. Selecione **Create Subtitle from Audio → (sua faixa)**
3. Ou arraste o SRT para a timeline
4. Clique direito → **Convert to Text+ Clip**

Agora cada legenda é um clip de texto editável!

---

## 5. Aplicando Cores nas Palavras (DaVinci Resolve)

### Entendendo o Sistema de Cores

O programa marca palavras importantes com cores no arquivo `_styled.srt`:

```
[COLOR:#FFFF00] = Amarelo (ênfase: muito, incrível, absurdo)
[COLOR:#FF6B00] = Laranja (forte: agora, pare, olha)
[COLOR:#FF0040] = Vermelho (emoção: amor, ódio, medo)
[COLOR:#FFFFFF] = Branco (normal)
```

### Passo a Passo para Colorir no DaVinci

#### Opção A: Manual (Mais Controle)

1. Abra o arquivo `video_keywords.txt` para ver as palavras destacadas
2. No DaVinci, selecione o clip de texto
3. Vá no painel **Inspector → Text**
4. Selecione a palavra que quer colorir
5. Mude a cor no **Font Color**

#### Opção B: Usando Text+ (Recomendado)

1. Na timeline, clique direito no texto → **Convert to Text+ Clip**
2. Vá em **Fusion** (aba inferior)
3. Selecione o nó **Text+**
4. Em **Styled Text**, você pode colorir palavras individualmente:
   - Selecione a palavra
   - Clique no ícone de cor
   - Escolha a cor

#### Opção C: Script Automático

Abra o **Console** do DaVinci (Workspace → Console) e cole:

```python
# Cores para palavras de destaque
keywords = {
    "incrível": (1, 1, 0),      # Amarelo
    "muito": (1, 1, 0),
    "agora": (1, 0.42, 0),      # Laranja
    "amor": (1, 0, 0.25),       # Vermelho
}

# O script procura e colore automaticamente
# (Requer conhecimento de scripting do DaVinci)
```

---

## 6. Personalizando Palavras e Cores

### Adicionar Novas Palavras de Destaque

Edite o arquivo `nlp_processor.py`:

```python
# Linha ~35 - Palavras de ênfase (ficam AMARELAS)
EMPHASIS_WORDS = {
    "muito", "incrível", "absurdo", "demais",
    "SUA_PALAVRA_AQUI",  # Adicione aqui
}

# Linha ~50 - Palavras de emoção (ficam VERMELHAS)
EMOTION_WORDS = {
    "amor", "ódio", "medo", "feliz",
    "SUA_PALAVRA_AQUI",  # Adicione aqui
}

# Linha ~65 - Verbos de ação (ficam LARANJAS)
ACTION_VERBS = {
    "agora", "pare", "olha", "veja",
    "SUA_PALAVRA_AQUI",  # Adicione aqui
}
```

### Mudar as Cores

Edite o arquivo `style_generator.py`:

```python
# Linha ~55 - Defina as cores em hexadecimal
"colors": {
    "normal": "#FFFFFF",      # Branco
    "emphasis": "#FFFF00",    # Amarelo → mude para qualquer cor
    "strong": "#FF6B00",      # Laranja
    "emotion": "#FF0040",     # Vermelho
}
```

**Dica:** Use um color picker online para escolher cores em hex.

---

## 7. Workflow Completo para TikTok/Reels

### Passo 1: Processar o Vídeo
1. Abra `AutoSub_Pro.bat`
2. Preset: **TikTok Viral**
3. Max words: **2**
4. Process Video

### Passo 2: No DaVinci Resolve
1. Importe o vídeo
2. Importe o `.srt`
3. Converta para Text+ (botão direito → Convert to Text+ Clip)

### Passo 3: Estilizar as Legendas
1. Selecione todos os clips de texto (Ctrl+A na faixa)
2. No Inspector, ajuste:
   - **Font:** Montserrat Black ou similar
   - **Size:** Grande (150+)
   - **Position:** Centro inferior
   - **Stroke:** Preto, 3-5px
   - **Shadow:** Opcional

### Passo 4: Colorir Palavras Importantes
1. Abra `video_keywords.txt`
2. Para cada palavra listada:
   - Encontre na timeline
   - Selecione a palavra no texto
   - Aplique a cor (amarelo para ênfase, etc.)

### Passo 5: Adicionar Animações
1. No Text+, vá em **Shading → Transform**
2. Anime **Size** de 120% para 100% (bounce)
3. Ou use **Position** para slide

---

## 8. Dicas e Truques

### Acelerar o Processamento
- Use modelo **Tiny** ou **Base**
- Desative NLP se não precisar de cores

### Melhorar a Precisão
- Use modelo **Small** ou **Medium**
- Sensitivity **High** para mais palavras coloridas

### Problemas Comuns

| Problema | Solução |
|----------|---------|
| Programa não abre | Rode `instalar.bat` novamente |
| Erro de spaCy | `venv\Scripts\python -m spacy download pt_core_news_sm` |
| Áudio não reconhecido | Verifique se FFmpeg está instalado |
| Legendas dessincronizadas | Use modelo maior (small/medium) |

---

## 9. Arquivos do Projeto

```
AutoSub Py/
├── AutoSub_Pro.bat      ← Abre a interface
├── autosub_pro_gui.py   ← Interface gráfica
├── autosub_pro.py       ← Processamento principal
├── nlp_processor.py     ← Detecção de palavras (EDITE AQUI)
├── style_generator.py   ← Cores e estilos (EDITE AQUI)
├── exporters.py         ← Exportação para editores
├── config.yaml          ← Configurações padrão
└── venv/                ← Ambiente Python
```

---

## Resumo Rápido

1. **Instalar:** `instalar.bat`
2. **Usar:** `AutoSub_Pro.bat` → Browse → Process
3. **DaVinci:** File → Import → Subtitle → selecione .srt
4. **Colorir:** Abra `_keywords.txt`, encontre palavras, colora manualmente
5. **Personalizar:** Edite `nlp_processor.py` para palavras, `style_generator.py` para cores
