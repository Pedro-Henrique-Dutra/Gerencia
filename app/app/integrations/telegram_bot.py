import logging
from app.services.funcoes_para_interacao_telegram import (
    nova, 
    receber_solicitacao, 
    receber_prioridade,
    receber_responsavel,
    receber_id,
    receber_campo,
    receber_novo_valor,
    cancelar,
    start,
    ajuda,
    listar,
    logger,
    atualizacao,
    TOKEN,
    SOLICITACAO,PRIORIDADE,RESPONSAVEL,ID,CAMPO,NOVO_VALOR
    )
from telegram.ext import (
    Application,
    CommandHandler,
    ConversationHandler,
    MessageHandler,
    filters,
)




def main():

    if not TOKEN:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN não configurado!"
        )

    application = (
        Application.builder()
        .token(TOKEN)
        .build()
    )
    # Habilita o formato de conversa para o cadastro
    cadastro_handler = ConversationHandler(

        entry_points=[
            CommandHandler("nova", nova)
        ],

        states={

            SOLICITACAO: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    receber_solicitacao
                )
            ],

            PRIORIDADE: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    receber_prioridade
                )
            ],

            RESPONSAVEL: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    receber_responsavel
                )
            ]
        },

        fallbacks=[
            CommandHandler("cancelar", cancelar)
        ]
        #allow_reentry=True,
        #per_user=True,
        #per_chat=True

    )

    atualizacao_handler = ConversationHandler(
        entry_points=[
            CommandHandler("atualizacao",atualizacao)
        ],
        states={
            ID: [
                            MessageHandler(
                                filters.TEXT & ~filters.COMMAND,
                                receber_id

                            )
                        ],
            
                        CAMPO: [
                            MessageHandler(
                                filters.TEXT & ~filters.COMMAND,
                                receber_campo
                            )
                        ],
            
                        NOVO_VALOR:[
                            MessageHandler(
                                    filters.TEXT & ~filters.COMMAND,
                                    receber_novo_valor
                            )]
        },
        fallbacks=[
                    CommandHandler("cancelar", cancelar)
                ]
    )

    application.add_handler(cadastro_handler)
    application.add_handler(atualizacao_handler)

    application.add_handler(
        CommandHandler("start", start)
    )

    application.add_handler(
        CommandHandler("ajuda", ajuda)
    )

    application.add_handler(
        CommandHandler("listar_tudo", listar)
    )

    logger.info("Bot Telegram iniciado!")

    application.run_polling()


if __name__ == "__main__":
    main()