import os
import time
import threading
import re
import requests
import time
import tkinter as tk
from tkinter import messagebox
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.keys import Keys

def iniciar_navegador(x=0, y=0, largura=300, altura=800):
    chrome_options = Options()
    chrome_options.add_argument('--ignore-certificate-errors')
    chrome_options.add_experimental_option('prefs', {
        "download.prompt_for_download": False,
        "download.directory_upgrade": True,
        "safebrowsing.enabled": True
    })
    navegador = webdriver.Chrome(service=ChromeService(executable_path='chromedriver.exe'), options=chrome_options)
    navegador.set_window_position(x, y)
    navegador.set_window_size(largura, altura)
    return navegador

def verificar_conexao(url="https://cas.correios.com.br/login?service=https%3A%2F%2Fssii.correios.com.br%2Fpages%2Finicio.jsf", timeout=10):
    try:
        requests.get(url, timeout=timeout)
        return True
    except requests.ConnectionError:
        return False

def ler_credenciais():
    try:
        with open("usuario.txt", "r", encoding="utf-8") as f_usuario:
            usuario = f_usuario.read().strip()
        with open("senha.txt", "r", encoding="utf-8") as f_senha:
            senha = f_senha.read().strip()
        if usuario and senha:
            return usuario, senha
        else:
            print("Arquivo de usuário ou senha está vazio.")
    except Exception as e:
        print(f"Erro ao ler arquivos de credenciais: {e}")
    return None, None

def processar_rastreamento(navegador_rastreamento, navegador_expedicao, objeto):
    try:
        WebDriverWait(navegador_rastreamento, 5).until(EC.element_to_be_clickable((By.ID, "formularioDaPagina:codRastreamentoSRO"))).clear()
        WebDriverWait(navegador_rastreamento, 5).until(EC.element_to_be_clickable((By.ID, "formularioDaPagina:codRastreamentoSRO"))).send_keys(objeto)
        try:
            WebDriverWait(navegador_rastreamento, 3).until(EC.element_to_be_clickable((By.ID, "formularioDaPagina:j_id202"))).click()
            WebDriverWait(navegador_rastreamento, 3).until(EC.element_to_be_clickable((By.ID, "spanAtivar"))).click()
            try:
                WebDriverWait(navegador_rastreamento, 3).until(EC.element_to_be_clickable((By.ID, "formmodalConfirmacao:btnConfirmarmodalConfirmacao"))).click()
            except TimeoutException:
                print("Botão de confirmação não encontrado.")
            navegador_rastreamento.refresh()
        except TimeoutException:
            print("Formulário de rastreamento não encontrado. Redirecionando para expedição...")
            processar_expedicao(navegador_expedicao, objeto)
    except Exception as e:
        print(f"Erro rastreamento: {e}")
        processar_expedicao(navegador_expedicao, objeto)
               
def processar_expedicao(navegador, objeto):
    try:
        campo = WebDriverWait(navegador, 5).until(
            EC.element_to_be_clickable((By.ID, "formLerEncomenda:edtCodigoObjeto"))
        )
        campo.send_keys(objeto)
        campo.send_keys(Keys.ENTER)  
    except Exception as e:
        print(f"Erro expedição: {e}")
                    
def processar_mapa_devolucao(navegador_mapa_devolucao, objeto):
    try:
        campo = WebDriverWait(navegador_mapa_devolucao, 10).until(
            EC.element_to_be_clickable((By.ID, "formularioDaPaginaInclusao:edtCodigoObjeto"))
        ).click()
        campo = WebDriverWait(navegador_mapa_devolucao, 10).until(
            EC.element_to_be_clickable((By.ID, "formularioDaPaginaInclusao:edtCodigoObjeto"))
        )
        campo.send_keys(objeto)
        campo.send_keys(Keys.ENTER)
        time.sleep(1)
        WebDriverWait(navegador_mapa_devolucao, 3).until(
            EC.element_to_be_clickable((By.XPATH, '//*[@id="formularioDaPaginaInclusao"]/input[3]'))
        ).click()

        # Troca para a nova aba
        abas = navegador_mapa_devolucao.window_handles
        navegador_mapa_devolucao.switch_to.window(abas[-1])

        WebDriverWait(navegador_mapa_devolucao, 5).until(EC.element_to_be_clickable((By.XPATH, '//*[@id="formularioDaPagina"]/input[4]'))).click()

                                   
    except Exception as e:
        print(f"Erro expedição: {e}") 
        
def processar_triagem(navegador, objeto):
    try:
        navegador.switch_to.window(navegador.window_handles[-1])  
        campo = WebDriverWait(navegador, 20).until(
            EC.visibility_of_element_located((By.ID, "formTriarObjetosRFB:edtCodigoObjeto"))
        )
        navegador.execute_script("arguments[0].removeAttribute('readonly');", campo)
        navegador.execute_script("arguments[0].removeAttribute('disabled');", campo)
        campo.send_keys(objeto)
        time.sleep(1)
        campo.send_keys(Keys.ENTER)
        print("Objeto enviado com sucesso.")
    except Exception as e:
        print(f"Erro triagem: {e}")
        
def sincronizar_processos(objeto, nav1, nav2, nav3, nav4):
    try:
        print(f"Iniciando processamento do objeto: {objeto}")
        processar_rastreamento(nav1, nav2, objeto)
        time.sleep(1)
        processar_expedicao(nav2, objeto)
        time.sleep(1)     
        processar_mapa_devolucao(nav3, objeto)
        time.sleep(1)
        processar_triagem(nav4, objeto)
        print(f"Objeto {objeto} processado nas quatro janelas.")
    except Exception as e:
        print(f"Erro ao sincronizar processos: {e}")
        
def validar_codigo_objeto(codigo):
    """
    Valida se o código do objeto segue o padrão dos Correios: 2 letras + 9 dígitos + 2 letras.
    Exemplo válido: LB123456789BR
    """
    padrao = r'^[A-Z]{2}[0-9]{9}[A-Z]{2}$'
    return bool(re.match(padrao, codigo.upper()))

def iniciar_quatro_navegadores(login, senha):
    import tkinter as tk
    root = tk.Tk()
    root.withdraw()
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    root.destroy()
    largura_janela = screen_width // 4
    altura_janela = screen_height -300
    nav1 = nav2 = nav3 = nav4 = None
    
    try:
        nav1 = iniciar_navegador(0, 0, largura_janela, altura_janela)
        nav1.get("https://cas.correios.com.br/login?service=https%3A%2F%2Fssii.correios.com.br%2Fpages%2Finicio.jsf")
        WebDriverWait(nav1, 10).until(EC.element_to_be_clickable((By.ID, "username"))).send_keys(login)
        WebDriverWait(nav1, 10).until(EC.element_to_be_clickable((By.ID, "password"))).send_keys(senha)
        WebDriverWait(nav1, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[@id="fm1"]/div/div[2]/button'))).click()
        WebDriverWait(nav1, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[@id="menuSeguranca"]'))).click()
        WebDriverWait(nav1, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[@id="menuPrincipal:menuBloqueioEncomenda"]'))).click()    
    except Exception as e:
        print(f"Erro ao iniciar navegador 1 (rastreamento): {e}")
               
    try:
        nav2 = iniciar_navegador(largura_janela, 0, largura_janela, altura_janela)
        nav2.get("https://cas.correios.com.br/login?service=https%3A%2F%2Fssii.correios.com.br%2Fpages%2Finicio.jsf")
        WebDriverWait(nav2, 10).until(EC.element_to_be_clickable((By.ID, "username"))).send_keys(login)
        WebDriverWait(nav2, 10).until(EC.element_to_be_clickable((By.ID, "password"))).send_keys(senha)
        WebDriverWait(nav2, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[@id="fm1"]/div/div[2]/button'))).click()
        WebDriverWait(nav2, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[@id="menuOperacoes"]'))).click()
        WebDriverWait(nav2, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[@id="menuPrincipal:menuExpedirObjeto"]'))).click()
        time.sleep(2)  
        abas = nav2.window_handles
        nav2.switch_to.window(abas[-1]) 
        WebDriverWait(nav2, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "#formLerEncomenda\\:linkPacketStandard > span"))
        )
        nav2.execute_script("document.querySelector('#formLerEncomenda\\\\:linkPacketStandard > span').click();")
        nav2.execute_script("document.body.style.zoom='30%'")
    except Exception as e:
        print(f"Erro ao iniciar navegador 2 (expedição): {e}")
        
    try:
        nav3 = iniciar_navegador(largura_janela * 2, 0, largura_janela, altura_janela)
        nav3.get("https://cas.correios.com.br/login?service=https%3A%2F%2Fssii.correios.com.br%2Fpages%2Finicio.jsf")
        WebDriverWait(nav3, 10).until(EC.element_to_be_clickable((By.ID, "username"))).send_keys(login)
        WebDriverWait(nav3, 10).until(EC.element_to_be_clickable((By.ID, "password"))).send_keys(senha)
        WebDriverWait(nav3, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[@id="fm1"]/div/div[2]/button'))).click()
        WebDriverWait(nav3, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[@id="menuGestaoOperacional"]/a'))).click()
        WebDriverWait(nav3, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[@id="menuPrincipal:menuMapaDevolucao"]'))).click()
        WebDriverWait(nav3, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[@id="formularioDaPagina"]/input[4]'))).click()
        abas = nav3.window_handles 
        nav3.switch_to.window(abas[-1])
        nav3.execute_script("document.querySelector('#formLerEncomenda\\\\:linkPacketStandard > span').click();")
        nav3.execute_script("document.body.style.zoom='30%'")
        time.sleep(2)

    except Exception as e:
        print(f"Erro ao iniciar navegador 2 (expedição): {e}")
        
    try:
        nav4 = iniciar_navegador(largura_janela * 3, 0, largura_janela, altura_janela)
        nav4.get("https://cas.correios.com.br/login?service=https%3A%2F%2Fssii.correios.com.br%2Fpages%2Finicio.jsf")
        WebDriverWait(nav4, 10).until(EC.element_to_be_clickable((By.ID, "username"))).send_keys(login)
        WebDriverWait(nav4, 10).until(EC.element_to_be_clickable((By.ID, "password"))).send_keys(senha)
        WebDriverWait(nav4, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[@id="fm1"]/div/div[2]/button'))).click()
        WebDriverWait(nav4, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[@id="menuOperacoes"]'))).click()
        WebDriverWait(nav4, 10).until(EC.element_to_be_clickable((By.XPATH, '//*[@id="menuPrincipal:menuTriarObjetosRFBMB"]'))).click()
    except Exception as e:
        print(f"Erro ao iniciar navegador 3 (triagem): {e}")
    return nav1, nav2, nav3, nav4

def obter_dados_tkinter():
    
    def centralizar_janela(janela, largura, altura, posicao='centro_inferior'):
        janela.update_idletasks()
        screen_largura = janela.winfo_screenwidth()
        screen_altura = janela.winfo_screenheight()
        if posicao == 'centro_inferior':
            x = (screen_largura // 2) - (largura // 2)
            y = screen_altura - altura - 80
        else:
            x = (screen_largura // 2) - (largura // 2)
            y = (screen_altura // 2) - (altura // 2)
        janela.geometry(f'{largura}x{altura}+{x}+{y}')
        
    def iniciar_processo():
        login, senha = ler_credenciais()
        if not login or not senha:
            messagebox.showwarning("Erro", "Credenciais inválidas.")
            return
        root.destroy()
        threading.Thread(target=lambda: abrir_interface_objetos(login, senha)).start()

    def abrir_interface_objetos(login, senha):
        nav1, nav2, nav3, nav4 = iniciar_quatro_navegadores(login, senha)
        janela_objetos = tk.Tk()
        janela_objetos.title("Sistema de Desbloqueio Expedição e Triagem RFB")
        janela_objetos.configure(bg='#17234E')
        largura = 1600
        altura = 230
        janela_objetos.geometry(f'{largura}x{altura}')
        janela_objetos.resizable(False, False)
        tk.Label(
            janela_objetos,
            text="Digite o código do objeto:",
            bg='#17234E',
            fg='white',
            font=("Arial", 16)
        ).pack(pady=15)
        entry_objeto = tk.Entry(janela_objetos, bg='white', fg='black', font=("Arial", 18), width=30)
        entry_objeto.pack(pady=10)
        entry_objeto.focus()

        def enviar_objeto():
            objeto = entry_objeto.get().strip()
            if not validar_codigo_objeto(objeto):
                messagebox.showwarning("Código inválido", "O código do objeto não está no formato correto.")
                return
            sincronizar_processos(objeto, nav1, nav2, nav3, nav4)
            entry_objeto.delete(0, tk.END)

        def verificar_leitura():
            texto = entry_objeto.get().strip()
            if len(texto) == 13:
                enviar_objeto()
            janela_objetos.after(500, verificar_leitura)
        verificar_leitura()
        botao_enviar = tk.Button(
            janela_objetos,
            text="Enviar",
            command=enviar_objeto,
            bg="#468146",
            fg="white",
            font=("Arial", 16),
            width=10,
            height=1
        )
        botao_enviar.pack(pady=15)

        centralizar_janela(janela_objetos, largura, altura, posicao='centro_inferior')
        janela_objetos.mainloop()

    root = tk.Tk()
    root.title("SDEX_Objetos")
    root.configure(bg='#17234E')
    root.geometry('300x100')
    root.resizable(False, False)

    tk.Label(root, text="Clique para iniciar o processo", bg='#17234E', fg='white', font=("Arial", 12)).pack(pady=20)
    botao = tk.Button(root, text="Iniciar", command=iniciar_processo, bg="#3078E2", fg="white", font=("Arial", 14))
    botao.pack(pady=10)

    centralizar_janela(root, 300, 150)
    root.mainloop()

obter_dados_tkinter()