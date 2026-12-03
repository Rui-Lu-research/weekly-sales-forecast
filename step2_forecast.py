# 第二步：用 Prophet 预测未来四周的销售额
#
# 输入是第一步产出的周度汇总表（需要有 week_start 和 total_sales 两列，
# 本机练手版和公开版的汇总表都是这个格式，所以这个脚本两边都能用）。
# 不完整的头尾周（is_partial_week 为真）先剔除，只拿完整周训练，
# 不然一天的数据会被模型当成一整周，预测会被带偏。
#
# Prophet 的关键设置：
# 1. 季节性用自动模式。数据满两年时它会自己启用年度季节性，
#    不满两年时自动关闭。本机练手数据只有 11 个月，年度季节性估不准，
#    所以关掉是对的。公开数据有四年，年度季节性会自动启用。
# 2. 周内季节性和日内季节性关掉，因为输入已经是周度汇总，
#    一周只有一个点，没有周内模式可学。
# 3. 预测结果给的是区间（yhat_lower 到 yhat_upper），不是一个死数，
#    写周报时要把区间一起报，这才是预测该有的样子。
#
# 用法：python step2_forecast.py <周度汇总表> <预测结果表> <预测图>
# 三个参数都不给时，默认跑公开版。

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from prophet import Prophet

WEEKS_TO_FORECAST = 4


def read_weekly_sales(file_path):
    """读入周度汇总表，剔除不完整周，整理成 Prophet 要的两列格式。"""
    weekly = pd.read_csv(file_path, parse_dates=["week_start"])
    if "is_partial_week" in weekly.columns:
        weekly = weekly[~weekly["is_partial_week"]]
    training_data = weekly[["week_start", "total_sales"]].rename(
        columns={"week_start": "ds", "total_sales": "y"}
    )
    return training_data


def build_forecast(training_data):
    """训练 Prophet 模型，返回历史加未来四周的完整预测表。"""
    model = Prophet(
        yearly_seasonality="auto",
        weekly_seasonality=False,
        daily_seasonality=False,
    )
    model.fit(training_data)
    future = model.make_future_dataframe(periods=WEEKS_TO_FORECAST, freq="W-MON")
    forecast = model.predict(future)
    return forecast


def save_forecast(forecast, training_data, output_file):
    """只把未来四周的预测存成表：周起始日、预测值、下限、上限。"""
    future_rows = forecast[forecast["ds"] > training_data["ds"].max()].copy()
    result = pd.DataFrame(
        {
            "week_start": future_rows["ds"].dt.date,
            "forecast_sales": future_rows["yhat"].round(2),
            "lower_bound": future_rows["yhat_lower"].round(2),
            "upper_bound": future_rows["yhat_upper"].round(2),
        }
    )
    result.to_csv(output_file, index=False, encoding="utf-8-sig")
    return result


def save_forecast_chart(forecast, training_data, chart_file):
    """画图：历史实际销售额、预测线和预测区间，一张图看清过去与未来。"""
    plt.figure(figsize=(11, 4.2))
    plt.plot(
        training_data["ds"],
        training_data["y"],
        linewidth=1.4,
        color="#4a6fa5",
        label="Actual weekly sales",
    )
    future_rows = forecast[forecast["ds"] > training_data["ds"].max()]
    plt.plot(
        future_rows["ds"],
        future_rows["yhat"],
        linewidth=1.8,
        color="#c0392b",
        marker="o",
        markersize=4,
        label="Forecast (next 4 weeks)",
    )
    plt.fill_between(
        future_rows["ds"],
        future_rows["yhat_lower"],
        future_rows["yhat_upper"],
        color="#c0392b",
        alpha=0.15,
        label="Forecast interval",
    )
    plt.ylabel("Weekly sales")
    plt.title("Weekly Sales Forecast with Prophet")
    plt.legend(loc="upper left", fontsize=8)
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(chart_file, dpi=200)
    plt.close()


def main():
    input_file = sys.argv[1] if len(sys.argv) > 1 else "weekly_sales_public.csv"
    output_file = sys.argv[2] if len(sys.argv) > 2 else "forecast_public.csv"
    chart_file = sys.argv[3] if len(sys.argv) > 3 else "forecast_chart_public.png"

    training_data = read_weekly_sales(input_file)
    print(f"训练数据：{len(training_data)} 个完整周，"
          f"{training_data['ds'].min().date()} 到 {training_data['ds'].max().date()}")

    forecast = build_forecast(training_data)
    result = save_forecast(forecast, training_data, output_file)
    save_forecast_chart(forecast, training_data, chart_file)

    print(f"未来四周预测已写入 {output_file}，预测图已保存为 {chart_file}")
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
