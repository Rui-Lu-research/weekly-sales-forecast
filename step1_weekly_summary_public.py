# 第一步（公开版本）：把 Sample Superstore 订单数据按周汇总
#
# 和本机练手版本做的是同一件事，只是换了输入数据：
# 输入是公开零售数据集 Sample Superstore 的逐笔订单，
# 输出 weekly_sales_public.csv，包含每周的销售额、订单行数、
# 当周卖得最好的品类，以及销售额比上一周的变化。
# 这一版的结果可以公开展示，上传 GitHub 的就是这一版。
#
# 数据来源：https://huggingface.co/datasets/An-j96/SuperstoreData
# 注意原始表的 Order Date 是月/日/年格式，例如 11/8/2016，
# 读入时必须按这个格式解析，不能让程序自己猜。

import pandas as pd

INPUT_FILE = "superstore_orders.csv"       # 公开数据集的逐笔订单
OUTPUT_FILE = "weekly_sales_public.csv"     # 周度汇总输出


def read_order_data(file_path):
    """读入订单数据，并按月/日/年格式解析下单日期。"""
    data = pd.read_csv(file_path)
    data["Order Date"] = pd.to_datetime(data["Order Date"], format="%m/%d/%Y")
    return data


def find_top_category(group):
    """找出一个分组里销售额最高的品类名称。"""
    sales_by_category = group.groupby("Category")["Sales"].sum()
    return sales_by_category.idxmax()


def build_weekly_summary(data):
    """按周（每周一为一周开始）汇总销售额，并算出与上一周的变化。"""
    data = data.copy()
    data["week_start"] = (
        data["Order Date"] - pd.to_timedelta(data["Order Date"].dt.weekday, unit="D")
    ).dt.normalize()

    weekly = (
        data.groupby("week_start")
        .agg(
            total_sales=("Sales", "sum"),
            order_lines=("Sales", "size"),
        )
        .reset_index()
    )

    top_categories = data.groupby("week_start").apply(find_top_category)
    weekly["top_category"] = weekly["week_start"].map(top_categories)

    weekly["change_from_last_week"] = weekly["total_sales"].diff()
    weekly["change_percent"] = (
        weekly["change_from_last_week"] / weekly["total_sales"].shift(1) * 100
    ).round(1)

    # 标记不完整的一周：数据范围没覆盖满 7 天的头尾不能和整周直接比
    first_date = data["Order Date"].min()
    last_date = data["Order Date"].max()
    covered_start = weekly["week_start"].clip(lower=first_date)
    covered_end = (weekly["week_start"] + pd.Timedelta(days=6)).clip(upper=last_date)
    weekly["days_covered"] = (covered_end - covered_start).dt.days + 1
    weekly["is_partial_week"] = weekly["days_covered"] < 7

    weekly["total_sales"] = weekly["total_sales"].round(2)
    weekly["change_from_last_week"] = weekly["change_from_last_week"].round(2)
    return weekly


def main():
    data = read_order_data(INPUT_FILE)
    weekly = build_weekly_summary(data)
    weekly.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")
    print(f"周度汇总完成：共 {len(weekly)} 周，已写入 {OUTPUT_FILE}")

    complete_weeks = weekly[~weekly["is_partial_week"]]
    latest = complete_weeks.iloc[-1]
    print()
    print("最近一个完整周：")
    print(f"  周起始日：{latest['week_start'].date()}")
    print(f"  销售额：{latest['total_sales']:,.0f} 美元")
    print(f"  比上一周：{latest['change_from_last_week']:+,.0f} 美元（{latest['change_percent']:+.1f}%）")
    print(f"  当周卖得最好的品类：{latest['top_category']}")


if __name__ == "__main__":
    main()
