import requests
from collections import defaultdict
import argparse
import csv

BASE_URL = "https://codeforces.com/api/"

def get_top_users(n=50):
    """Pega os top n usuários ativos do Codeforces."""
    url = BASE_URL + "user.ratedList?activeOnly=true"
    resp = requests.get(url).json()
    users = resp["result"]
    top_users = [u["handle"] for u in users[:n]]
    return top_users

def get_problems_by_rating(rating):
    """Pega todos os problemas com rating exato, com tags e link."""
    url = BASE_URL + "problemset.problems"
    resp = requests.get(url).json()
    problems = resp["result"]["problems"]
    result = []
    problem_info = {}  # (contestId, index) -> {"tags": [...]}
    for p in problems:
        r = p.get("rating")
        contestId = p.get("contestId")
        index = p.get("index")
        tags = p.get("tags", [])
        if r == rating and contestId and index:
            key = (contestId, index)
            result.append(key)
            problem_info[key] = {"tags": tags}
    print(f"Problemas encontrados com rating {rating}: {len(result)}")
    return result, problem_info

def get_solved_problems(handle):
    """Retorna o set de (contestId, index) que o usuário resolveu."""
    url = BASE_URL + f"user.status?handle={handle}"
    resp = requests.get(url).json()
    submissions = resp["result"]
    solved = set()
    for sub in submissions:
        if sub.get("verdict") == "OK":
            p = sub.get("problem", {})
            contestId = p.get("contestId")
            index = p.get("index")
            if contestId and index:
                solved.add((contestId, index))
    return solved

def problems_solved_by_group(users, rating):
    """Retorna problemas do rating filtrado, com contagem de quantos da lista resolveram."""
    problems, problem_info = get_problems_by_rating(rating)
    solved_count = defaultdict(int)

    user_solved = {}
    for u in users:
        print(f"Buscando problemas resolvidos por {u}...")
        user_solved[u] = get_solved_problems(u)
        print(f"{u} resolveu {len(user_solved[u])} problemas.")

    for problem in problems:
        for u in users:
            if problem in user_solved[u]:
                solved_count[problem] += 1

    sorted_problems = sorted(solved_count.items(), key=lambda x: -x[1])
    return sorted_problems, problem_info

def export_to_csv(data, problem_info, rating):
    filename = f"cf_problems_{rating}.csv"
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Link", "Tags", "SolvedCount"])
        for (contestId, index), count in data:
            info = problem_info.get((contestId, index), {})
            link = f"https://codeforces.com/contest/{contestId}/problem/{index}"
            tags = ", ".join(info.get("tags", []))
            writer.writerow([link, tags, count])
    print(f"CSV exportado: {filename}")

def export_to_markdown(data, problem_info, rating):
    filename = f"cf_problems_{rating}.md"
    with open(filename, "w", encoding="utf-8") as f:
        f.write("| Link | Tags | SolvedCount |\n")
        f.write("|------|------|-------------|\n")
        for (contestId, index), count in data:
            info = problem_info.get((contestId, index), {})
            link = f"https://codeforces.com/contest/{contestId}/problem/{index}"
            tags = ", ".join(info.get("tags", []))
            f.write(f"| [{link}]({link}) | {tags} | {count} |\n")
    print(f"Markdown exportado: {filename}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Codeforces problems solved by top users with tags")
    parser.add_argument("--users", nargs="+", help="Lista de handles do Codeforces (opcional, default = top 50)")
    parser.add_argument("--rating", type=int, required=True, help="Rating exato dos problemas")
    parser.add_argument("--csv", action="store_true", help="Exportar resultados para CSV")
    parser.add_argument("--md", action="store_true", help="Exportar resultados para Markdown")
    args = parser.parse_args()

    # se users não fornecido, pega top 50
    if args.users:
        users = args.users
    else:
        print("Nenhum usuário fornecido, buscando top 50 do Codeforces...")
        users = get_top_users(50)

    result, problem_info = problems_solved_by_group(users, args.rating)

    print("\nResultados:\n")
    if not result:
        print("Nenhum problema resolvido pelo grupo com esse rating.")
    for (contestId, index), count in result:
        info = problem_info.get((contestId, index), {})
        link = f"https://codeforces.com/contest/{contestId}/problem/{index}"
        tags = ", ".join(info.get("tags", []))
        print(f"{tags} | {link} | resolvido por {count}/{len(users)}")

    if args.csv:
        export_to_csv(result, problem_info, args.rating)
    if args.md:
        export_to_markdown(result, problem_info, args.rating)
