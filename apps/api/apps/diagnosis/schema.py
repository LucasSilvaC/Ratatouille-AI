"""Descrição OpenAPI da coleta; a validação permanece no domínio."""

from .catalog import default_questions


def registration_schema():
    properties, required = {}, []
    for question in default_questions():
        name = question["codigo"].split(".")[1]
        kind = question["tipo"]
        field = {"title": question["pergunta"]}
        if kind == "escolha_multipla":
            field.update(type="array", uniqueItems=True, minItems=question.get("escolhas_minimas", 0),
                         maxItems=len(question["opcoes"]),
                         items={"type": "string", "enum": [o["valor"] for o in question["opcoes"]]})
        elif kind == "escolha_unica":
            field.update(type="string", enum=[o["valor"] for o in question["opcoes"]])
        elif kind == "numero":
            field.update(type="number", minimum=question["numero_minimo"],
                         maximum=question["numero_maximo"], multipleOf=10 ** -question["casas_decimais"])
        elif kind == "booleano":
            field.update(type="boolean")
        elif kind == "data":
            field.update(type="string", format="date",
                         description="Data ISO não futura; idade de 0 a 120 anos.")
        else:
            field.update(type="string", minLength=question.get("texto_minimo", 1),
                         maxLength=question["texto_maximo"])
        if question["obrigatoria"]:
            required.append(name)
        properties[name] = field
    return {"type": "object", "additionalProperties": False,
            "properties": properties, "required": required}
