# 第三步：把汇总和预测数字交给大模型，生成一段周报摘要
#
# 做法：先从第一步的周度汇总表和第二步的预测表里取出关键数字，
# 按固定模板拼成一段提示词，再调用 Claude 接口生成周报。
# 模板里写死了两条规矩，这两条是这一步的关键，面试可以讲：
# 1. 只许使用给定的数字，不许自己编数，也不许推算没给的指标。
# 2. 预测必须带区间，不许只报一个点数。
#
# 没有接口密钥时，脚本会把拼好的提示词存成文件，
# 可以先手动贴给 Claude 或 ChatGPT 看效果，流程一样跑得通。
# 有密钥时把密钥放在环境变量 ANTHROPIC_API_KEY 里，脚本会自动调用。
#
# 用法：python step3_weekly_report.py <周度汇总表> <预测表> <周报输出文件>

import json
import os
import sys
import urllib.request

import pandas as pd

MODEL_NAME = "claude-sonnet-4-5"
API_URL = "https://api.anthropic.com/v1/messages"

PROMPT_TEMPLATE = """You are writing the summary section of a weekly sales report. \
Use only the numbers given below. Do not invent any figure, and do not \
calculate new metrics that are not provided. Report the forecast as a \
range using the lower and upper bounds, not as a single number. \
Write about 150 words in a plain, professional tone, in three short \
paragraphs: what happened this week, what drove it, and what the next \
four weeks look like.

Latest complete week (week starting {week_start}):
- Total sales: {total_sales:,.0f}
- Change versus the previous week: {change_percent:+.1f}%
- Best-selling category: {top_item}

Forecast for the next four weeks:
- Expected total sales across the four weeks: about {forecast_total:,.0f}
- Weekly forecast range: from {forecast_low:,.0f} to {forecast_high:,.0f} \
(forecast values with uncertainty intervals included)
"""


def collect_report_numbers(weekly_file, forecast_file):
    """从汇总表和预测表里取出写周报需要的关键数字。"""
    weekly = pd.read_csv(weekly_file, parse_dates=["week_start"])
    if "is_partial_week" in weekly.columns:
        weekly = weekly[~weekly["is_partial_week"]]
    latest = weekly.iloc[-1]

    top_item_column = "top_product" if "top_product" in weekly.columns else "top_category"

    forecast = pd.read_csv(forecast_file)
    numbers = {
        "week_start": latest["week_start"].date(),
        "total_sales": latest["total_sales"],
        "change_percent": latest["change_percent"],
        "top_item": latest[top_item_column],
        "forecast_total": forecast["forecast_sales"].sum(),
        "forecast_low": forecast["lower_bound"].min(),
        "forecast_high": forecast["upper_bound"].max(),
    }
    return numbers


def build_prompt(numbers):
    """把数字按固定模板拼成提示词。"""
    return PROMPT_TEMPLATE.format(**numbers)


def call_claude(prompt):
    """调用 Claude 接口生成周报正文。"""
    request_body = json.dumps(
        {
            "model": MODEL_NAME,
            "max_tokens": 600,
            "messages": [{"role": "user", "content": prompt}],
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        API_URL,
        data=request_body,
        headers={
            "content-type": "application/json",
            "x-api-key": os.environ["ANTHROPIC_API_KEY"],
            "anthropic-version": "2023-06-01",
        },
    )
    with urllib.request.urlopen(request) as response:
        result = json.load(response)
    return result["content"][0]["text"]


def main():
    weekly_file = sys.argv[1] if len(sys.argv) > 1 else "weekly_sales_public.csv"
    forecast_file = sys.argv[2] if len(sys.argv) > 2 else "forecast_public.csv"
    report_file = sys.argv[3] if len(sys.argv) > 3 else "weekly_report_public.md"

    numbers = collect_report_numbers(weekly_file, forecast_file)
    prompt = build_prompt(numbers)

    if "ANTHROPIC_API_KEY" in os.environ:
        report_text = call_claude(prompt)
        with open(report_file, "w", encoding="utf-8") as file:
            file.write(report_text)
        print(f"周报已生成并写入 {report_file}")
    else:
        prompt_file = report_file.replace(".md", "_prompt.txt")
        with open(prompt_file, "w", encoding="utf-8") as file:
            file.write(prompt)
        print("没有检测到 ANTHROPIC_API_KEY，暂不调用接口。")
        print(f"拼好的提示词已写入 {prompt_file}，可手动贴给 Claude 或 ChatGPT 生成周报。")


if __name__ == "__main__":
    main()
