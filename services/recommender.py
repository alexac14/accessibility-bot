def _score_match(
    place: Place,
    chain: Chain | None,
    norm_name: str,
    name_query: str,
    street_name: str,
    house_number: str | None,
    addr_tokens: list[str],
) -> int:
    score = 0
    place_name_lower = place.name.lower()
    place_addr_lower = place.address.lower()
    chain_name_lower = chain.name.lower() if chain else ""

    # ── Совпадение по названию ───────────────────────────────────
    if norm_name and (norm_name in place_name_lower or norm_name in chain_name_lower):
        score += 50
    elif name_query and (name_query in place_name_lower or name_query in chain_name_lower):
        score += 40
    else:
        name_words = norm_name.split()
        for word in name_words:
            if len(word) >= 3 and word in place_name_lower:
                score += 15
            if len(word) >= 3 and word in chain_name_lower:
                score += 10

    if score == 0:
        return 0

    # ── Совпадение по номеру дома — ЖЁСТКАЯ ПРОВЕРКА ────────────
    # Если пользователь указал номер дома — он ОБЯЗАН совпасть.
    # Несовпадение сразу возвращает 0 (объект не подходит).
    if house_number:
        # Нормализуем: убираем пробелы, приводим к нижнему регистру
        # "45к1" → "45к1", "45 к1" → "45к1", "45 корп 1" → "45к1"
        def normalize_house(h: str) -> str:
            h = h.lower().strip()
            h = h.replace(" корп ", "к").replace(" корпус ", "к")
            h = h.replace(" к ", "к").replace(" ", "")
            return h

        user_house = normalize_house(house_number)
        place_addr_norm = normalize_house(place_addr_lower)

        if user_house not in place_addr_norm:
            return 0  # номер не совпал — объект точно не тот

        score += 30  # номер совпал — бонус

    # ── Совпадение по названию улицы ────────────────────────────
    if street_name and street_name in place_addr_lower:
        score += 40
    else:
        matched_tokens = 0
        for token in addr_tokens:
            if len(token) >= 3 and token in place_addr_lower:
                matched_tokens += 1
        score += matched_tokens * 10

    return score