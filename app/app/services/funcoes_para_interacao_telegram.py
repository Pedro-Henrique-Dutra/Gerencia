import os
import logging
import httpx

from app.services.functions_proc import Prioridades

from telegram import Update
from telegram.ext import (
    ContextTypes,
    ConversationHandler,
    
)
# Configuração dos logs
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

logger = logging.getLogger(__name__)

# Configuração de autenticação
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
API_URL = os.getenv(
    "FLASK_API_URL",
    "http://python:5000"
)

# Configuração das  variaveis globais
# Configurações dentro do models
(
    ID, SOLICITACAO, STATUS,
    STAUST_INTERNO, RESPONSAVEL, PRIORIDADE, 
    ORIGEM, CRIACAO, CAMPO,
    NOVO_VALOR
) = range(10)




# Interação com o usuário (inicialização do bot)
async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    usuario = update.effective_user
    
    await update.message.reply_text(
        f"Olá, {usuario.first_name}!\n\n"
        "Bem-vindo ao sistema de solicitações.\n\n"
        "Comandos disponíveis:\n"
        "/nova - Nova solicitação\n"
        "/listar_tudo - Listar atividades\n"
        "/atualizacao para atualizar uma atividade cadastrada\n"
        "/ajuda - Ajuda\n"
        f"{API_URL}/api/tudo, hello"
    )


async def ajuda(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    await update.message.reply_text(
        "Sistema de gerenciamento de atividades.\n\n"
        "Utilize /nova para cadastrar uma solicitação.\n"
        "Utilize /listar_tudo para listar as atividades cadastradas\n"
        "Utilize /atualizacao para atualizar a atividade cadastrada \n"
        "Utile /ajuda para exibir esta mensagem de ajuda"
    )

# Tratamento para inserção de uma nova atividade
async def nova(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    await update.message.reply_text(
        "Vamos cadastrar uma nova solicitação!\n\n"
        "Insira o que está ocorrendo para a abertura da solicitação"
    )

    return SOLICITACAO

async def receber_solicitacao(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    solicitacao = update.message.text.strip()

    context.user_data["subject"] = solicitacao

    await update.message.reply_text(
        "Qual é a prioridade?\n\n"
        "0 - Baixa\n"
        "1 - Média\n"
        "2 - Alta\n"
        )

    return PRIORIDADE

async def receber_prioridade(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    try:
        prioridade = int(update.message.text.strip())

        if prioridade not in Prioridades:
            raise ValueError

    except ValueError:

        await update.message.reply_text(
            "Prioridade inválida!\n"
            "Digite um número entre 0 e 2."
        )

        return PRIORIDADE

    context.user_data["prioridade"] = prioridade

    await update.message.reply_text(
        "Quem será o responsável pela atividade?\n"
        "Informe o setor"
    )

    return RESPONSAVEL

async def enviar_atividade_api(dados):
    
    async with httpx.AsyncClient(timeout=15.0) as client:

        resposta = await client.post(
            f"{API_URL}/api/envio",
            json=dados
        )

        resposta.raise_for_status()

        return resposta.json()
    
async def atualizar_atividade_api(atividade_id, campo, valor):
    if campo in ("prioridade","status"):
        async with httpx.AsyncClient(timeout=15.0) as client:
            resposta = await client.put(
                f"{API_URL}/api/atualiza",
                json={
                    "id": atividade_id,
                    campo: valor
                }
            )

            resposta.raise_for_status()
            return resposta.json()

async def receber_responsavel(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    responsavel = update.message.text.strip()

    if not responsavel:
        await update.message.reply_text(
            "Informe um responsável válido."
        )
        return RESPONSAVEL

    context.user_data["responsavel"] = responsavel

    await update.message.reply_text(
        "Dados coletados!\n\n"
        f"Solicitação: {context.user_data['subject']}\n"
        f"Prioridade: {Prioridades[context.user_data['prioridade']]}\n"
        f"Responsável: {responsavel}"
    )

    # Recupera os dados coletados anteriormente
    dados = {
        "subject": context.user_data["subject"],
        "prioridade": context.user_data["prioridade"],
        "responsavel": context.user_data["responsavel"],
        "origem": "Telegram"
    } 
    
    try:

        # Envia os dados para a API Flask
        resultado = await enviar_atividade_api(dados)

        atividade = resultado.get("dados", {})

        # Recupera o número da prioridade
        prioridade = dados["prioridade"]

        # Converte o número para texto
        prioridade_texto = Prioridades.get(
            prioridade,
            "Não informada"
        )

        await update.message.reply_text(
            "✅ SOLICITAÇÃO CADASTRADA COM SUCESSO!\n\n"
            f"ID: {atividade.get('id', 'N/A')}\n"
            f"Solicitação: {dados['subject']}\n"
            f"Prioridade: {prioridade_texto}\n"
            f"Responsável: {responsavel}\n"
            f"Origem: {dados['origem']}"
        )

        # Limpa os dados temporários
        context.user_data.clear()

        return ConversationHandler.END

    except httpx.TimeoutException:

        logger.exception("Tempo limite excedido ao enviar atividade")

        await update.message.reply_text(
            "O servidor demorou para responder.\n"
            "Não foi possível confirmar o cadastro."
        )

        return RESPONSAVEL

    except httpx.HTTPError:

        logger.exception("Erro ao enviar atividade para a API")

        await update.message.reply_text(
            "Não foi possível cadastrar a atividade.\n"
            "Verifique a conexão com o servidor e tente novamente "
            "informando o responsável."
        )

        return RESPONSAVEL

    except Exception:

        logger.exception("Erro inesperado no cadastro")

        await update.message.reply_text(
            "Ocorreu um erro inesperado ao cadastrar a atividade."
        )

        return RESPONSAVEL

async def cancelar(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    context.user_data.clear()

    await update.message.reply_text(
        "Cadastro cancelado!"
    )

    return ConversationHandler.END

async def listar(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:

            resposta = await client.get(
                f"{API_URL}/api/tudo"
            )

            resposta.raise_for_status()

            dados = resposta.json()

        if not dados.get("success"):
            await update.message.reply_text(
                "Não foi possível consultar as atividades."
            )
            return

        atividades = dados.get("dados", [])

        if not atividades:
            await update.message.reply_text(
                "Não existem atividades cadastradas."
            )
            return

        mensagem = "📋 ATIVIDADES CADASTRADAS\n\n"

        for atividade in atividades:

            prioridade_num = atividade.get("prioridade")

            prioridade_texto = Prioridades.get(
                prioridade_num,
                "Não informada"
            )

            mensagem += (
                f"🔹 Solicitação #{atividade.get('id', 'N/A')}\n"
                f"Descrição: {atividade.get('subject', 'Não informada')}\n"
                f"Status: {atividade.get('status', 'Não informado')}\n"
                f"Prioridade: {prioridade_texto}\n"
                f"Responsável: {atividade.get('responsavel') or 'Não informado'}\n\n"
            )

        await update.message.reply_text(mensagem)

    except httpx.TimeoutException:

        await update.message.reply_text(
            "A consulta demorou muito. Tente novamente."
        )

    except httpx.HTTPError:

        logger.exception("Erro na comunicação com a API Flask")

        await update.message.reply_text(
            "Não foi possível conectar ao sistema de solicitações."
        )

    except Exception:

        logger.exception("Erro inesperado ao listar atividades")

        await update.message.reply_text(
            "Ocorreu um erro ao consultar as atividades."
        )


# Manipulação do banco 
async def atualizacao(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    await update.message.reply_text(
        "Insira o  número da solicitação a ser alterada "
    )
    return ID

async def receber_id(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    try:
        atividade_id = int(update.message.text.strip())

        if atividade_id <= 0:
            raise ValueError

    except ValueError:
        await update.message.reply_text(
            "ID inválido! Informe um número inteiro positivo."
        )
        return ID

    context.user_data["atividade_id"] = atividade_id

    await update.message.reply_text(
        "Qual informação deseja atualizar?\n\n"
        "1 - Descrição\n"
        "2 - Status\n"
        "3 - Responsável\n"
        "4 - Urgência"
    )

    return CAMPO
async def receber_campo(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    campo_alt = update.message.text.strip()

    campos = {
        "1": ("subject", "Informe a nova descrição."),
        "2": ("status", "Informe o novo status."),
        "3": ("responsavel", "Informe o novo responsável."),
        "4": ("prioridade", "Informe a nova urgência (0 - Baixa, 1 - Média ou 2 - Alta).")
    }

    if campo_alt not in campos:
        await update.message.reply_text(
            "Opção inválida!\n"
            "Escolha uma opção entre 1 e 4."
        )
        return CAMPO

    campo, mensagem = campos[campo_alt]
    print()
    context.user_data["campo_alt"] = campo

    await update.message.reply_text(mensagem)

    return NOVO_VALOR
       
async def receber_novo_valor(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    novo_valor = update.message.text.strip()

    atividade_id = context.user_data.get("atividade_id")
    campo = context.user_data.get("campo_alt")

    # Verifica se os dados anteriores existem
    if atividade_id is None or campo is None:
        await update.message.reply_text(
            "Dados da atualização não encontrados. "
            "Inicie novamente com /atualizacao."
        )
        context.user_data.clear()
        return ConversationHandler.END

    # Não permite valores vazios
    if not novo_valor:
        await update.message.reply_text(
            "O valor não pode ficar vazio. Informe novamente:"
        )
        return NOVO_VALOR

    # Validação da prioridade
    if campo == "prioridade":
        try:
            novo_valor = int(novo_valor)

            if novo_valor not in Prioridades:
                raise ValueError

        except ValueError:
            await update.message.reply_text(
                "Prioridade inválida!\n"
                "Informe:\n"
                "0 - Baixa\n"
                "1 - Média\n"
                "2 - Alta"
            )
            return NOVO_VALOR
    resultado = await atualizar_atividade_api(
                atividade_id,
                campo,
                novo_valor
            )
    try:
        resultado = await atualizar_atividade_api(
            atividade_id,
            campo,
            novo_valor
        )

        if not resultado.get("success"):
            await update.message.reply_text(
                resultado.get(
                    "mensagem",
                    f"Não foi possível atualizar a solicitação.{resultado}"
                )
            )
            return ConversationHandler.END

        # Exibe prioridade por extenso
        valor_exibicao = novo_valor

        if campo == "prioridade":
            valor_exibicao = Prioridades.get(
                novo_valor,
                "Não informada"
            )

        await update.message.reply_text(
            "✅ SOLICITAÇÃO ATUALIZADA COM SUCESSO!\n\n"
            f"ID: {atividade_id}\n"
            f"Campo alterado: {campo}\n"
            f"Novo valor: {valor_exibicao}"
        )

        context.user_data.pop("atividade_id", None)
        context.user_data.pop("campo_alt", None)

        return ConversationHandler.END

    except httpx.TimeoutException:
        logger.exception("Tempo limite ao atualizar solicitação")

        await update.message.reply_text(
            "O servidor demorou para responder. "
            "Não foi possível confirmar a atualização."
        )
        return NOVO_VALOR

    except httpx.HTTPStatusError as erro:
        logger.exception("Erro HTTP ao atualizar solicitação")

        if erro.response.status_code == 404:
            await update.message.reply_text(
                f"Solicitação {atividade_id} não encontrada.\n"
            )
            return ConversationHandler.END

        await update.message.reply_text(
            "A API recusou a atualização. Verifique os dados "
            "e tente novamente."
        )
        return NOVO_VALOR

    except httpx.HTTPError:
        logger.exception("Erro de comunicação com a API")

        await update.message.reply_text(
            "Não foi possível conectar ao servidor."
        )
        return NOVO_VALOR