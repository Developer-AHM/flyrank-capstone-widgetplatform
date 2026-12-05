from app.repositories import submissions as repo


def list_submissions(owner_id, widget_id, limit, offset):
    items = repo.list_for_owner(owner_id, widget_id, limit, offset)
    total = repo.count_for_owner(owner_id, widget_id)
    return {"total": total, "limit": limit, "offset": offset, "items": items}


def stats(owner_id):
    per_day, per_widget, per_country = repo.stats_for_owner(owner_id)
    return {
        "total": sum(r["n"] for r in per_widget),
        "per_day": [{"day": str(r["day"]), "count": r["n"]} for r in per_day],
        "per_widget": [{"widget_id": r["widget_id"], "title": r["title"], "count": r["n"]} for r in per_widget],
        "per_country": [{"country": r["country"], "count": r["n"]} for r in per_country],
    }