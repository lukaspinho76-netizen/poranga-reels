import os
from kivy.app import App
from kivy.clock import Clock, mainthread
from kivy.lang import Builder
from kivy.core.window import Window
from PIL import Image, ImageDraw, ImageFont
from jnius import autoclass
from android import activity

Helper = autoclass('br.poranga.ReelsHelper')
Atividade = autoclass('org.kivy.android.PythonActivity')
Intent = autoclass('android.content.Intent')

L, A = 1080, 1920
FONTE = os.path.join(os.path.dirname(__file__), 'fontes', 'Poppins-Bold.ttf')

TELA = '''
#:import dp kivy.metrics.dp
<B@Button>:
    size_hint_y: None
    height: dp(52)
<T@ToggleButton>:
    allow_no_selection: False
<R@Label>:
    size_hint_y: None
    height: dp(30)
ScrollView:
    BoxLayout:
        orientation: 'vertical'
        padding: dp(16)
        spacing: dp(10)
        size_hint_y: None
        height: self.minimum_height
        R:
            text: 'Poranga Blog - Criar Reels'
        BoxLayout:
            size_hint_y: None
            height: dp(52)
            T:
                id: video
                text: 'Vídeo MP4'
                group: 'modo'
                state: 'down'
                on_release: app.limpar()
            T:
                text: 'Imagem'
                group: 'modo'
                on_release: app.limpar()
        B:
            text: 'Selecionar arquivo'
            on_release: app.escolher()
        R:
            text: 'Título (máx. 300)'
        TextInput:
            id: texto
            size_hint_y: None
            height: dp(110)
        R:
            text: 'Legenda (máx. 1000)'
        TextInput:
            id: legenda
            size_hint_y: None
            height: dp(130)
        Spinner:
            id: rodape
            size_hint_y: None
            height: dp(52)
            text: 'Poranga Blog'
            values: ['Poranga Blog', 'Bombeiros Civil de Poranga']
        B:
            id: criar
            text: 'CRIAR REELS'
            on_release: app.criar()
        B:
            text: 'Publicar no Instagram'
            on_release: app.publicar()
        R:
            id: status
            text_size: self.width, None
            height: max(dp(60), self.texture_size[1])
            halign: 'center'
'''

def quebrar(texto, fonte, maximo):
    linhas = []
    for paragrafo in texto.split('\n'):
        linha = ''
        for letra in paragrafo:
            if fonte.getlength(linha + letra) > maximo:
                corte = linha.rfind(' ')
                if corte > 0:
                    linhas.append(linha[:corte])
                    linha = linha[corte + 1:]
                else:
                    linhas.append(linha)
                    linha = ''
            linha += letra
        linhas.append(linha)
    return linhas

def criar_camada(titulo, rodape, destino):
    img = Image.new('RGBA', (L, A), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def escrever(x, y, t, tam, cor, sombra):
        f = ImageFont.truetype(FONTE, tam)
        d.text((x + sombra, y + sombra), t, font=f, fill='black')
        d.text((x, y), t, font=f, fill=cor)

    escrever(60, 100, 'PORANGA BLOG', 42, '#0066CC', 3)
    tam = 58
    while True:  # reduz a fonte se o título passar do espaço
        f = ImageFont.truetype(FONTE, tam)
        linhas = quebrar(titulo, f, L - 120)
        if 1320 + len(linhas) * (tam + 15) <= 1800 or tam <= 24:
            break
        tam -= 2
    for i, linha in enumerate(linhas):
        escrever(60, 1320 + i * (tam + 15), linha, tam, 'white', 3)
    largura = ImageFont.truetype(FONTE, 32).getlength(rodape)
    escrever((L - largura) / 2, 1820, rodape, 32, 'white', 2)
    img.save(destino)

class ReelsApp(App):
    arquivo = None
    ocupado = False
    saida = ''

    def build(self):
        Window.softinput_mode = 'below_target'
        activity.bind(on_activity_result=self.recebido)
        return Builder.load_string(TELA)

    def avisar(self, t):
        self.root.ids.status.text = t

    def modo(self):
        return 'video' if self.root.ids.video.state == 'down' else 'imagem'

    def limpar(self):
        self.arquivo = None
        self.avisar('')

    def escolher(self):
        i = Intent(Intent.ACTION_GET_CONTENT)
        i.addCategory(Intent.CATEGORY_OPENABLE)
        i.setType('video/mp4' if self.modo() == 'video' else 'image/*')
        Atividade.mActivity.startActivityForResult(i, 7)

    @mainthread
    def recebido(self, pedido, resultado, dados):
        if pedido != 7 or resultado != -1 or dados is None:
            return
        try:
            self.arquivo = Helper.importar(Atividade.mActivity, dados.getData(), self.modo())
            self.avisar('Arquivo selecionado.')
        except Exception as e:
            self.arquivo = None
            self.avisar(str(e))

    def criar(self):
        texto = self.root.ids.texto.text.strip()
        if self.ocupado:
            return
        if not self.arquivo:
            return self.avisar('Selecione o arquivo.')
        if not texto:
            return self.avisar('Digite um título para o Reels.')
        if len(texto) > 300:
            return self.avisar('O título não pode ultrapassar 300 caracteres.')
        if len(self.root.ids.legenda.text.strip()) > 1000:
            return self.avisar('A legenda não pode ultrapassar 1000 caracteres.')
        camada = os.path.join(self.user_data_dir, 'camada.png')
        criar_camada(texto, self.root.ids.rodape.text, camada)
        self.ocupado = True
        self.saida = ''
        self.avisar('Processando... não feche o app.')
        Helper.criar(Atividade.mActivity, self.arquivo, camada, self.modo() == 'imagem')
        Clock.schedule_interval(self.verificar, 1)

    def verificar(self, dt):
        estado = Helper.estado
        if estado == 'processando':
            return True
        self.ocupado = False
        if estado.startswith('ok:'):
            self.saida = estado[3:]
            self.avisar('Reels salvo na galeria, em Movies/PorangaReels.')
        else:
            self.avisar(estado)
        return False

    def publicar(self):
        if not self.saida:
            return self.avisar('Crie o Reels primeiro.')
        Helper.publicar(Atividade.mActivity, self.saida, self.root.ids.legenda.text.strip())

    def on_pause(self):
        return True

ReelsApp().run()
