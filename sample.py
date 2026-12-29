def matching_items(groups, target):
    matches = []
    for group in groups:
        for item in group:
            if item == target:
                matches.append(item)
    return matches
