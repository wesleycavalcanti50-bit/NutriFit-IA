# 🥗 NutriFit IA

### Saúde, rotina e economia com Inteligência Artificial

Projeto Final — Fase 1
Desenvolvimento de um Agente de Inteligência Artificial

---

## 1. Descrição do projeto

O NutriFit IA é um agente de inteligência artificial
desenvolvido para auxiliar na organização alimentar,
no planejamento financeiro das compras de supermercado
e na organização de atividades físicas.

A aplicação utiliza informações fornecidas pelo usuário
para gerar planejamentos semanais personalizados,
considerando seus objetivos, necessidades, restrições
e disponibilidade financeira.

---

## 2. Problema identificado

Muitas pessoas possuem dificuldades para organizar
uma rotina saudável, conciliar atividades físicas
e planejar suas compras de supermercado.

Além disso, a falta de planejamento pode contribuir
para gastos desnecessários e dificuldades na manutenção
de hábitos saudáveis.

O NutriFit IA foi desenvolvido para auxiliar
na resolução desses problemas.

---

## 3. Objetivo

Desenvolver um agente de inteligência artificial
funcional, capaz de receber informações do usuário,
processá-las por meio de um modelo de IA e apresentar
um planejamento semanal estruturado.

### Objetivos específicos

- Organizar refeições semanais.
- Auxiliar no planejamento das compras.
- Estimar custos de supermercado.
- Considerar o orçamento do usuário.
- Organizar atividades físicas.
- Disponibilizar relatórios em PDF.
- Incentivar hábitos saudáveis.

---

## 4. Público-alvo

Adultos que desejam organizar sua alimentação,
suas atividades físicas e suas despesas
com supermercado.

O sistema possui finalidade educativa e organizacional.

---

## 5. Funcionalidades

### Planejamento alimentar

- Cardápio de segunda a domingo.
- Refeições organizadas por dia.
- Consideração de restrições alimentares.
- Personalização conforme o objetivo informado.

### Lista de supermercado

- Produtos organizados por categoria.
- Quantidades sugeridas.
- Estimativas de preços.
- Cálculo do custo total.
- Resumo financeiro por categoria.

### Planejamento de exercícios

- Rotina semanal de atividades físicas.
- Exercícios em casa ou na academia.
- Grupo muscular trabalhado.
- Séries e repetições.
- Tempo de descanso.
- Orientações de execução.
- Controle de exercícios concluídos.

### Gerenciamento de planos

- Cadastro de modelos de planejamento.
- Edição de modelos.
- Exclusão de modelos.
- Armazenamento em banco de dados SQLite.

### Personalização visual

- Tema masculino azul.
- Tema feminino rosa.
- Interface responsiva.
- Relatórios personalizados conforme o tema.

### Relatórios PDF

- Planejamento alimentar.
- Lista de supermercado.
- Rotina de exercícios.

---

## 6. Tecnologias utilizadas

| Tecnologia | Finalidade |
|------------|------------|
| Python | Desenvolvimento da aplicação |
| Streamlit | Interface do usuário |
| Groq API | Integração com inteligência artificial |
| GPT OSS 120B | Modelo de inteligência artificial |
| SQLite3 | Banco de dados |
| FPDF2 | Geração de relatórios PDF |
| Python-dotenv | Variáveis de ambiente |
| HTML e CSS | Personalização visual |
| JSON | Estruturação das respostas da IA |

### Infraestrutura prevista

- GitHub: versionamento do código.
- Render: publicação da aplicação em nuvem.

---

## 7. Engenharia de prompt

O agente utiliza a metodologia RAO + COSTAR.

### RAO

- Role: papel do agente.
- Action: ação executada.
- Objective: objetivo.

### COSTAR

- Context: contexto.
- Objective: objetivo.
- Style: estilo.
- Tone: tom.
- Audience: público.
- Response: formato da resposta.

O prompt principal encontra-se no arquivo prompt.md.

A resposta da inteligência artificial é organizada
em formato JSON, permitindo que o Python processe
e apresente as informações de forma estruturada.

---

## 8. Arquitetura da aplicação

```mermaid
flowchart TD
    A[Usuario] --> B[Interface Streamlit]
    B --> C[Aplicacao Python]
    C --> D[Prompt RAO + COSTAR]
    D --> E[Groq API]
    E --> F[GPT OSS 120B]
    F --> G[Resposta JSON]
    G --> H[Validacao dos dados]
    H --> I[Planejamento personalizado]
    I --> J[Usuario]
    C --> K[Banco SQLite]
    I --> L[Relatorios PDF]
```

---

## 9. Estrutura do projeto

```text
NutriFit-IA/
│
├── app.py
├── prompt.md
├── README.md
├── requirements.txt
├── style.css
├── .gitignore
├── .env
└── nutricao_compras.db
```

### Descrição dos arquivos

- app.py: código principal da aplicação.
- prompt.md: engenharia de prompt do agente.
- README.md: documentação do projeto.
- requirements.txt: dependências do sistema.
- style.css: identidade visual.
- .gitignore: proteção de arquivos privados.
- .env: configuração local da chave da API.
- nutricao_compras.db: banco de dados SQLite.

O arquivo .env não deve ser publicado no GitHub.

O banco de dados local é criado automaticamente
pela aplicação quando necessário.

---

## 10. Instalação

### Pré-requisitos

- Python.
- Gerenciador de pacotes pip.
- Chave de API da Groq.

### Instalar as dependências

Execute no terminal:

```bash
python -m pip install -r requirements.txt
```

---

## 11. Configuração da API

Crie um arquivo chamado .env na pasta do projeto.

Adicione as seguintes variáveis:

```env
GROQ_API_KEY=SUA_CHAVE_AQUI
GROQ_MODEL=openai/gpt-oss-120b
```

A chave pode ser obtida no console da Groq:

https://console.groq.com/

Nunca compartilhe ou publique sua chave de API.

---

## 12. Como executar

Execute no terminal:

```bash
streamlit run app.py
```

A aplicação será aberta no navegador.

Endereço local padrão:

http://localhost:8501

---

## 13. Como utilizar

1. Abra a aplicação.
2. Selecione o perfil visual.
3. Informe seu nome.
4. Informe idade, altura e peso.
5. Selecione seu objetivo.
6. Informe as restrições alimentares.
7. Informe o orçamento semanal.
8. Selecione o local de treinamento.
9. Informe o nível de experiência.
10. Confirme o consentimento.
11. Clique em Gerar planejamento.
12. Consulte os resultados.
13. Faça o download dos relatórios PDF.

---

## 14. Banco de dados

O NutriFit IA utiliza SQLite3 para armazenar
os modelos de planejamento cadastrados.

O sistema permite realizar operações CRUD:

- Create: cadastrar.
- Read: consultar.
- Update: atualizar.
- Delete: excluir.

O banco de dados é inicializado automaticamente.

Os planejamentos gerados pela IA permanecem
na sessão da aplicação, enquanto os modelos
cadastrados são armazenados no SQLite.

---

## 15. Testes realizados

- Inicialização da aplicação.
- Entrada de informações do usuário.
- Comunicação com a API da Groq.
- Geração de planejamento.
- Processamento de respostas JSON.
- Geração dos relatórios PDF.
- Alteração do tema visual.
- Tratamento de erros.

Novos testes serão realizados antes da publicação.

---

## 16. Segurança e responsabilidade

A chave da API é armazenada em variável de ambiente.

O nome do usuário e o tema visual não são enviados
à API de inteligência artificial.

Os preços apresentados são estimativas e podem variar
conforme a região e o estabelecimento.

O NutriFit IA possui finalidade educativa.

A aplicação não substitui acompanhamento médico,
nutricional ou de profissionais de educação física.

---

## 17. Imagens da aplicação

As imagens da interface serão adicionadas
após a organização do repositório no GitHub.

---

## 18. Aplicação publicada

Status: aguardando publicação em nuvem.

O endereço público será inserido após
a conclusão do deploy.

---

## 19. Melhorias futuras

- Cadastro individual de usuários.
- Histórico de planejamentos gerados.
- Acompanhamento da evolução física.
- Integração com preços reais de supermercados.
- Comparação de custos entre estabelecimentos.
- Banco de dados em nuvem.
- Aplicativo para dispositivos móveis.
- Integração com profissionais de saúde.

---

## 20. Autor

Wesley Cavalcanti

Turma: A preencher

Projeto acadêmico de desenvolvimento
de um agente de inteligência artificial.

---

## NutriFit IA

Inteligência artificial aplicada à saúde,
organização da rotina e economia.