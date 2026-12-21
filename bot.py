import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from mega import Mega
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

# Coloque o token do seu bot gerado no @BotFather aqui (ou configure nas variáveis de ambiente do Render)
TOKEN = os.environ.get("TELEGRAM_TOKEN", "SEU_TOKEN_AQUI")

# --- Servidor Web simples para manter o Render ativo ---
class SimpleHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot esta online!")

def run_web_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(("0.0.0.0", port), SimpleHandler)
    server.serve_forever()

# --- Lógica do Bot no Telegram ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Olá! Envie um link público de vídeo do Mega.nz e eu vou baixar e mandar aqui.")

async def handle_mega_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    
    if "mega.nz" not in url:
        await update.message.reply_text("Por favor, envie um link válido do Mega.nz.")
        return

    status_msg = await update.message.reply_text("⏳ Baixando o vídeo do Mega... Isso pode demorar um pouco.")
    file_path = None

    try:
        mega = Mega()
        m = mega.login()  # Login anônimo para links públicos
        
        # Baixa o arquivo para a pasta atual
        file_path = m.download_url(url)
        
        await status_msg.edit_text("📤 Download concluído! Enviando o vídeo para o Telegram...")
        
        # Envia o vídeo para o chat
        with open(file_path, "rb") as video_file:
            await update.message.reply_video(video=video_file, supports_streaming=True)
            
        await status_msg.delete()

    except Exception as e:
        await status_msg.edit_text(f"❌ Erro ao processar o link: {str(e)}")
        
    finally:
        # Apaga o arquivo do servidor para não lotar a memória do Render
        if file_path and os.path.exists(file_path):
            os.remove(file_path)

def main():
    # Inicia o servidor web em paralelo
    threading.Thread(target=run_web_server, daemon=True).start()

    # Inicia o bot do Telegram
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_mega_link))

    print("Bot iniciado...")
    app.run_polling()

if name == "main":
    main()
