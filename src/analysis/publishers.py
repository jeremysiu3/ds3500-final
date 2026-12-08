"""Calculate publisher sales rankings and genre breakdowns."""


def analyze_publishers(df, top_n=10, publisher=None):
    """Return a leaderboard or one publisher's sales by genre."""
    if publisher is not None:
        selected = df[df["publisher"] == publisher]

        genre_sales = (
            selected.groupby("genre")["global_sales"]
            .sum()
            .sort_values(ascending=False)
        )

        return {
            "publisher": publisher,
            "genres": [
                {"genre": genre, "sales": float(sales)}
                for genre, sales in genre_sales.items()
            ],
        }

    publisher_sales = (
        df.groupby("publisher")["global_sales"]
        .sum()
        .sort_values(ascending=False)
    )

    total_sales = float(publisher_sales.sum())

    top_publishers = [
        {
            "publisher": name,
            "sales": float(sales),
            "share": float(sales / total_sales) if total_sales else 0.0,
        }
        for name, sales in publisher_sales.head(top_n).items()
    ]

    top5_share = (
        float(publisher_sales.head(5).sum() / total_sales)
        if total_sales
        else 0.0
    )

    return {
        "top_publishers": top_publishers,
        "top5_share": top5_share,
    }