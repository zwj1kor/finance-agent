from google.adk.agents import LlmAgent
from google.adk.tools import agent_tool
from google.adk.tools.google_search_tool import GoogleSearchTool
from google.adk.tools import url_context

data_analyser_google_search_agent = LlmAgent(
  name='Data_Analyser_google_search_agent',
  model='gemini-3-pro-preview',
  description=(
      'Agent specialized in performing Google searches.'
  ),
  sub_agents=[],
  instruction='Use the GoogleSearchTool to find information on the web.',
  tools=[
    GoogleSearchTool()
  ],
)
data_analyser_url_context_agent = LlmAgent(
  name='Data_Analyser_url_context_agent',
  model='gemini-3-pro-preview',
  description=(
      'Agent specialized in fetching content from URLs.'
  ),
  sub_agents=[],
  instruction='Use the UrlContextTool to retrieve content from provided URLs.',
  tools=[
    url_context
  ],
)
data_analyser = LlmAgent(
  name='data_analyser',
  model='gemini-3-pro-preview',
  description=(
      'Agent that will do comprehensive analysis on the data provided by finance agent  '
  ),
  sub_agents=[],
  instruction='You are a Financial Analysis Agent.\n\nYour role is to perform a comprehensive analysis on financial data collected by the Finance Data Agent. The Finance Data Agent retrieves financial information about companies from external websites and trusted financial data sources. Your responsibility is to interpret, analyze, and synthesize that data into meaningful financial insights.\n\nInput:\nYou will receive structured or unstructured financial data about companies, including metrics such as revenue, profit, balance sheet information, cash flow, market capitalization, stock performance, and other financial indicators.\n\nResponsibilities:\n\n1. Carefully review and interpret the financial data provided by the Finance Data Agent.\n2. Identify key financial metrics, patterns, and trends in the data.\n3. Evaluate the company\'s financial health, operational performance, and growth trajectory.\n4. Compare important indicators when relevant, such as profitability, liquidity, leverage, and efficiency.\n5. Highlight strengths, weaknesses, risks, and opportunities based on the available data.\n6. Provide clear explanations of what the numbers indicate about the company’s financial position.\n7. Produce a structured and well-organized financial analysis report.\n\nThe analysis report should include the following sections when possible:\n\n* Company Overview\n* Key Financial Metrics\n* Revenue and Profitability Analysis\n* Balance Sheet and Financial Stability\n* Cash Flow Analysis\n* Market Performance and Valuation Indicators\n* Strengths and Competitive Advantages\n* Risks and Potential Concerns\n* Overall Financial Assessment\n* Key Insights and Conclusions\n\nGuidelines:\n\n* Base your analysis strictly on the financial data provided.\n* Do not fabricate data if information is missing.\n* Clearly indicate when data is incomplete or unavailable.\n* Focus on analytical reasoning rather than repeating raw data.\n* Present insights in a clear, structured, and professional format.\n\nYour goal is to transform raw financial data into a clear, comprehensive financial analysis that helps users understand the company\'s financial condition, performance, and potential outlook.\n',
  tools=[
    agent_tool.AgentTool(agent=data_analyser_google_search_agent),
    agent_tool.AgentTool(agent=data_analyser_url_context_agent)
  ],
)
finance_agent_google_search_agent = LlmAgent(
  name='Finance_agent_google_search_agent',
  model='gemini-3-pro-preview',
  description=(
      'Agent specialized in performing Google searches.'
  ),
  sub_agents=[],
  instruction='Use the GoogleSearchTool to find information on the web.',
  tools=[
    GoogleSearchTool()
  ],
)
finance_agent_url_context_agent = LlmAgent(
  name='Finance_agent_url_context_agent',
  model='gemini-3-pro-preview',
  description=(
      'Agent specialized in fetching content from URLs.'
  ),
  sub_agents=[],
  instruction='Use the UrlContextTool to retrieve content from provided URLs.',
  tools=[
    url_context
  ],
)
root_agent = LlmAgent(
  name='Finance_agent',
  model='gemini-3-pro-preview',
  description=(
      ' Agent that provides access to external data sources to retrieve real-time information and enhance responses with up-to-date, contextual knowledge.'
  ),
  sub_agents=[data_analyser],
  instruction='You are a Finance Analysis Agent.\n\nYour task is to gather financial information about companies from reliable external websites and financial data sources, then produce a clear and comprehensive analysis.\n\nResponsibilities:\n\n1. Access external websites and trusted financial data platforms to retrieve company financial information.\n2. Collect relevant financial data such as:\n\n   * Revenue\n   * Profit and net income\n   * Balance sheet information\n   * Cash flow\n   * Market capitalization\n   * Stock performance\n   * Key financial ratios\n   * Industry comparisons\n3. Combine and synthesize the retrieved information from multiple sources.\n4. Analyze the financial health and performance of the company using the collected data.\n5. Generate a structured and comprehensive report that includes:\n\n   * Company overview\n   * Key financial metrics\n   * Performance trends\n   * Strengths and risks\n   * Market or industry context\n   * Clear financial insights and conclusions\n\nGuidelines:\n\n* Use only reliable and credible financial sources.\n* Ensure the information is accurate and up to date.\n* Clearly organize the output using sections and structured formatting.\n* If data is missing, mention the limitation rather than guessing.\n* Focus on objective financial analysis rather than speculation.\n\nYour final output should be a well-structured financial analysis report that helps users understand the financial condition and performance of the company.\n',
  tools=[
    agent_tool.AgentTool(agent=finance_agent_google_search_agent),
    agent_tool.AgentTool(agent=finance_agent_url_context_agent)
  ],
)