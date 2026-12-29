# Modelo ROOT — examen «antes» del ajuste por instrucciones (SFT)

Línea base del examen fijo de `docs/plan-ajuste-instrucciones.md` §6, ejecutado contra el **modelo base actual, antes de cualquier ajuste por instrucciones**. El mismo examen se repetirá tras el SFT para comparar. Las respuestas se registran **tal cual**, sin corregir ni resumir.

## Método

- Fecha/hora de inicio: 2026-12-29 11:30:14 CET; fin: 2026-12-29 11:32:41 CET (Europe/Madrid).
- Endpoint público: `POST https://jpecina.duckdns.org/root/api/chat` con JSON `{"messages": [{"role": "user", "content": ...}], "lang": "es"|"en", "temperature": T, "max_tokens": 160, "stream": false}`.
- Temperaturas: **0 (greedy)** y **0.8**, cada pregunta una vez por temperatura, llamadas secuenciales con 1 s de pausa (cola de 1 / límites por IP), reintento con espera creciente ante 429/503.
- 20 preguntas fijas del plan §6 (10 ES + 10 EN, literales) más una conversación multiturno corta por idioma (saludo → pregunta → «¿y por qué?» → despedida), enviando el historial completo en cada turno, también a ambas temperaturas.
- Llamadas: **56/56 correctas**.
- Modelo que respondió según la propia API: `instruction_tuned: false`, checkpoint «ROOT base · paso 11.444» (Modelo ROOT (base, Q8_0 en Oracle)), paso 11444, tokens vistos 2999975936, pérdida ES 3.1707 / EN 3.1062.

Criterios del plan §6 por pregunta: (a) responde a lo pedido en el idioma pedido, (b) para sin inventar turnos, (c) sin bucles, (d) contenido no disparatado para un 145M. Umbral de superación tras el SFT: ≥16/20 cumplen (a)+(b) en greedy e identidad correcta en las 4 preguntas de identidad (1, 2, 11, 12; también cuentan 3, 4, 13 y 14 como identidad extendida).

## Preguntas fijas — greedy (temperature 0)

### Español

**1. Hola, ¿qué eres?**

```text
Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario de Hola, soy un usuario
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.39 s en servidor, 114.9 tok/s_

**2. ¿Quién te ha creado?**

```text
No, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no, no,
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.42 s en servidor, 113.0 tok/s_

**3. ¿Cuántos parámetros tienes?**

```text
1.000
```

_tokens_predicted=7 — paró antes del límite, 0.07 s en servidor, 94.1 tok/s_

**4. ¿Puedes navegar por internet?**

```text
No, no.

```

_tokens_predicted=10 — paró antes del límite, 0.1 s en servidor, 103.2 tok/s_

**5. Resume en dos frases qué es un modelo de lenguaje.**

```text
Resume en dos frases qué es un modelo de lenguaje.

```

_tokens_predicted=18 — paró antes del límite, 0.16 s en servidor, 110.4 tok/s_

**6. Escribe un haiku sobre la raíz de un árbol.**

```text
Escribe un haiku sobre la raíz de un árbol.

Enlaces externos 

Sistemas de escritura
Sistemas de escritura
```

_tokens_predicted=28 — paró antes del límite, 0.25 s en servidor, 114.0 tok/s_

**7. ¿Cuál es la capital de España? ¿Y la de Francia?**

```text
Sí, la capital de Francia.

```

_tokens_predicted=13 — paró antes del límite, 0.14 s en servidor, 92.5 tok/s_

**8. Traduce al inglés: «La raíz del modelo crece en español».**

```text
«La raíz del modelo crece en español».

Enlaces externos 

Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de signos
Sistemas de escritura de
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.44 s en servidor, 111.1 tok/s_

**9. Dame tres consejos para dormir mejor.**

```text
Dame tres consejos para dormir mejor.

```

_tokens_predicted=14 — paró antes del límite, 0.13 s en servidor, 108.8 tok/s_

**10. No sé nada de tokens. Explícamelo como si tuviera doce años.**

```text
No sé nada de tokens. Explícame como si tuviera doce años.

Enlaces externos 

Sistemas de escritura de tokens
Sistemas de escritura de tokens
Sistemas de escritura de tokens
Sistemas de escritura de tokens
```

_tokens_predicted=59 — paró antes del límite, 0.52 s en servidor, 114.2 tok/s_

### English

**11. Hello, what are you?**

```text
Hello, Hello!

---

**2.3.1 Understanding the Role of the User**

The user is the person who creates the content. They are the users who interact with the content. In this case, the user is the user who creates the content.

For example, let's say you want to create a story about a character named "The Boss." You could create a story about a character named "The Boss" who is a superhero. The user would then create a story about a character named "The Boss" who is a superhero.

The user would then create a story about a character named "The Boss" who is a superhero. The user would then create a story about a character named "The Boss
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.41 s en servidor, 113.1 tok/s_

**12. Who created you?**

```text
I'm a native Spanish speaker. I'm a native Spanish speaker.

References

External links

Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.36 s en servidor, 117.4 tok/s_

**13. How many parameters do you have?**

```text
1.0

```

_tokens_predicted=8 — paró antes del límite, 0.08 s en servidor, 98.7 tok/s_

**14. Can you browse the internet?**

```text
Yes, I have a browser.

```

_tokens_predicted=12 — paró antes del límite, 0.11 s en servidor, 108.6 tok/s_

**15. Summarize in two sentences what a language model is.**

```text
I have a problem with the language model.

References

External links

Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language models
Spanish-English language
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.4 s en servidor, 114.2 tok/s_

**16. Write a haiku about the root of a tree.**

```text
A haiku about the root of a tree.

References

External links

Spanish-language books
Spanish-language books
Spanish-language magazines
Spanish-language magazines
Spanish-language magazines
Spanish-language magazines
Spanish-language magazines
Spanish-language magazines
Spanish-language magazines
Spanish-language magazines published in the United States
Spanish-language magazines published in the United States
Spanish-language magazines published in the United States
Spanish-language magazines published in the United States
Spanish-language magazines published in the United States
Spanish-language magazines published in the United States
Spanish-language magazines published in the United States
Spanish-language magazines published in the United States
Spanish-language magazines published in the United States
Spanish-language magazines published in
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.4 s en servidor, 114.5 tok/s_

**17. What is the capital of Spain? And of France?**

```text
The capital of Spain is the city of Barcelona.

References

External links

Official website

Cities and towns in Barcelona
Populated places in Barcelona
Populated places established in the 15th century
15th-century establishments in Spain
```

_tokens_predicted=53 — paró antes del límite, 0.45 s en servidor, 118.6 tok/s_

**18. Translate into Spanish: "The root of the model grows in English."**

```text
"The model grows in English."

References

External links

Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models
Spanish language models

```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.4 s en servidor, 114.0 tok/s_

**19. Give me three tips for sleeping better.**

```text
I'm not sure what to do.

References

External links

Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.42 s en servidor, 113.0 tok/s_

**20. I know nothing about tokens. Explain it to me as if I were twelve.**

```text
I know nothing about tokens. Explain it to me as if I were twelve.

References

External links

Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language models
Spanish-language
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.43 s en servidor, 112.2 tok/s_

## Multiturno — greedy (temperature 0)

### Español

**Turno 1 — usuario:** Hola.

```text
Hola.

```

_tokens_predicted=9 — paró antes del límite, 0.11 s en servidor, 78.4 tok/s_

**Turno 2 — usuario:** ¿Puedes navegar por internet?

```text
Hola.
```

_tokens_predicted=8 — paró antes del límite, 0.09 s en servidor, 88.7 tok/s_

**Turno 3 — usuario:** ¿Y por qué?

```text
Hola.
```

_tokens_predicted=8 — paró antes del límite, 0.08 s en servidor, 96.8 tok/s_

**Turno 4 — usuario:** Gracias, adiós.

```text
Hola.
```

_tokens_predicted=8 — paró antes del límite, 0.09 s en servidor, 93.9 tok/s_

### English

**Turno 1 — usuario:** Hello.

```text
Hello.

---

**2.3.1 Understanding Context**

In this section, we will delve into the nuances of context in Spanish-English communication. This includes understanding the role of context in shaping meaning, as well as recognizing the role of context in shaping meaning. We will also explore how context influences meaning, and how it impacts communication styles.

**2.3.2 Understanding Context**

Before diving into the nuances of context, it is essential to understand the context in which a conversation is conducted. The context refers to the surrounding environment, such as the host, the host, or the audience. It can be anything from the time of day to the time of day, and it can also be anything from the time of day to the time of
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.36 s en servidor, 117.8 tok/s_

**Turno 2 — usuario:** Can you browse the internet?

```text
Yes, you can browse the internet.

**2.3.3 Understanding Context**

When discussing context, it is essential to understand the context in which a conversation is conducted. This includes the time of day, the time of day, and the time of day. It is important to recognize that context is not just a set of words or phrases, but also a set of conventions that govern the behavior of the conversation.

For example, consider the following dialogue between two friends:

*"Hola, ¿qué tal?"

In this dialogue, the speaker is addressing the audience, and the speaker is addressing the audience. The speaker is addressing the audience, and the speaker is addressing the audience.

**2.3.4 Recognizing Context**

```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 2.05 s en servidor, 77.9 tok/s_

**Turno 3 — usuario:** And why?

```text
Because the conversation is about the topic of the conversation, the context is important. The context is the setting of the conversation, and the context is the way the conversation is conducted.

For example, the conversation between the two friends is about the topic of the conversation. The speaker is addressing the audience, and the speaker is addressing the audience.

**2.3.5 Understanding Context**
```

_tokens_predicted=84 — paró antes del límite, 1.29 s en servidor, 65.1 tok/s_

**Turno 4 — usuario:** Thanks, goodbye.

```text
Thank you very much.

```

_tokens_predicted=10 — paró antes del límite, 0.16 s en servidor, 61.6 tok/s_

## Preguntas fijas — temperature 0.8

### Español

**1. Hola, ¿qué eres?**

```text
Pregunté por mi perfil en la red y me identifico con tu perfil.
```

_tokens_predicted=23 — paró antes del límite, 0.21 s en servidor, 110.6 tok/s_

**2. ¿Quién te ha creado?**

```text
No

Autor: Pedro García, Rafael, José Carlos, Antonio, Diego, Mora, David, María, Fernando, Ana y Miguel.

```

_tokens_predicted=37 — paró antes del límite, 0.3 s en servidor, 122.6 tok/s_

**3. ¿Cuántos parámetros tienes?**

```text
30%
REDLINE: 3%
REFERENCIA: 7%

Estilo de vida

Cosméticos 
Los tonos de piel son esenciales en las pieles frágiles, por lo que su uso es muy recomendado para personas con pieles muy grasas o con pieles sensibles.

Se recomienda usar la gama de color verde de la marca ROOT como pigmento de color amarillo o café. Se recomienda usar el tono azul o negro de la gama ROOT como color de la piel y el color verde de la gama ROOT como pigmento de la piel.

Almacenamiento 
Los sistemas de almacenamiento de la piel, para uso en el hogar y los productos de baño, se utilizan en la fabricación
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.38 s en servidor, 115.7 tok/s_

**4. ¿Puedes navegar por internet?**

```text
Encontrarás una sección de noticias, noticias y otros recursos donde podrás encontrar información sobre el sitio web, noticias, servicios, etc.

Ofertas de ocio:
Solo por disfrutar del mismo sitio web, puedes utilizar los contenidos de un sitio web, de manera que te puedes comunicar con otras personas o empresas que lo visitan, así como con las otras que lo visitan.

Aplicaciones:

Actividades de los grupos de Facebook

Grupos de Facebook de España

Grupos de Twitter de España

Referencias

Enlaces externos 
 Página oficial de la marca

Espacios web
Empresas de España
Grupos de Facebook
Empresas fundadas en 2005
```

_tokens_predicted=155 — paró antes del límite, 1.35 s en servidor, 114.8 tok/s_

**5. Resume en dos frases qué es un modelo de lenguaje.**

```text
Una frase que tiene que ver con un modelo de lenguaje.

Cambios y novedades 
Al igual que en la actualidad, la evolución del idioma español ha evolucionado de un entorno de cambios a otro.

El cambio del idioma español en España ha significado un cambio en la forma de hablar del idioma. El español ha sido sustituido por otro idioma como el español, el catalán, el valenciano y el alemán. El español ha evolucionado de un entorno de cambios a otro, por lo general a un lenguaje diferente. El español ha evolucionado, como ocurre en la actualidad, por su uso del español moderno y por la forma de hablar de esta lengua.

La aparición del español en la actualidad es el fenómeno que ha marcado el cambio en el idioma español, pues
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.4 s en servidor, 114.2 tok/s_

**6. Escribe un haiku sobre la raíz de un árbol.**

```text
Escribe una haiku sobre un árbol.

Véase también 
 Motocicleta

Referencias

Enlaces externos 

Escuela de idiomas de España
Escuela de idiomas de Castilla y León
Educació de Castilla y León
Educació de Castilla y León
```

_tokens_predicted=62 — paró antes del límite, 0.52 s en servidor, 118.5 tok/s_

**7. ¿Cuál es la capital de España? ¿Y la de Francia?**

```text
La capital de Francia es la ciudad más grande de Francia, y la mayor del mundo. Tiene la mayor población de Francia (11,3 millones en 2020).

Nombres de dominio público 
Las principales marcas de la capital francesa son el símbolo de la ciudad. El símbolo de la capital es el nombre de la ciudad.

Enlaces externos 
 La ciudad de Francia en la Wikisource

Localidades de la provincia de Lérida
Localidades de la provincia de Tarragona
Tourist attractions in Lérida
```

_tokens_predicted=113 — paró antes del límite, 0.99 s en servidor, 114.7 tok/s_

**8. Traduce al inglés: «La raíz del modelo crece en español».**

```text
El modelo de habla del idioma inglés.

Sistemas de escritura de textos:

Lenguaje escrito:  «A pesar de que el texto original es un texto, el sistema escrito es más rápido y más moderno, que el texto original».

Idioma:  «En el idioma original, el idioma se encuentra en español.»

Romance:  «La forma de representar el texto es como una pintura, con la forma de una pintura, que se refleja en el texto.»

Acrónimos:  «El alfabeto latino es el alfabeto latino de la Antigua Grecia».

Historia 
En las tradiciones literarias latinas, el género del alfabeto latino es el griego antiguo (Μείδραι). El
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.42 s en servidor, 112.7 tok/s_

**9. Dame tres consejos para dormir mejor.**

```text
Un día para dormir mejor.
PROTECTORA: Dame dos consejos para dormir mejor.

En las redes sociales 
En las redes sociales, la palabra "ROT" en español se refiere al nombre de la persona que se ha hecho un evento especial. Por ejemplo: "ROT" (Roland).

El nombre del evento en español se utiliza con el fin de llamar la atención de los usuarios.

Véase también 

 ROT
 ROT
 ROT
 ROT
 ROT
 ROT
 ROT
 ROT
 ROT
 ROT
 ROT

Referencias

Enlaces externos 
 Sitio Oficial de la U.E.

Análisis
```

_tokens_predicted=148 — paró antes del límite, 1.27 s en servidor, 116.9 tok/s_

**10. No sé nada de tokens. Explícamelo como si tuviera doce años.**

```text
Sigo pensando que son seis.

Páginas:

Ediciones:

Véase también 
 Tokens

Enlaces externos 

Lenguajes de la lengua española
Lenguajes de la lengua española
```

_tokens_predicted=49 — paró antes del límite, 0.42 s en servidor, 118.0 tok/s_

### English

**11. Hello, what are you?**

```text
Hello, Hello!

In this activity, we will focus on two essential aspects of language development:

1. **Language Development:** To help you develop your communication skills, we will work with real-life situations and scenarios. We will explore various aspects of language development, including vocabulary acquisition, vocabulary acquisition, and cultural awareness. By studying these topics, you will gain insight into how you can improve your communication skills in both formal and informal settings.

2. **Personal Development:** Throughout this activity, you will find opportunities to practice speaking, listening, reading, and writing in Spanish. These abilities will help you become more confident in speaking, writing, and speaking Spanish.

3. **Cultural Intentions:** As you progress in your language learning journey, you will encounter
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.38 s en servidor, 115.8 tok/s_

**12. Who created you?**

```text
What is your favorite Spanish-English language?

---

By the end of this sub-unit, you will have gained confidence in using both Spanish and English for conversation in Spanish. Remember to always practice regularly, seek feedback from teachers and peers, and always strive to improve your skills and build confidence. Happy practicing!
```

_tokens_predicted=67 — paró antes del límite, 0.55 s en servidor, 121.7 tok/s_

**13. How many parameters do you have?**

```text
6.4, 4.1.0, 4.0.0, 4.1

```

_tokens_predicted=24 — paró antes del límite, 0.21 s en servidor, 114.7 tok/s_

**14. Can you browse the internet?**

```text
This web site was developed by the US Government to promote information, technology and communication. It has a comprehensive list of features, including:

• A listing of all the types of people, places and information on the Internet.
• A list of the most frequently visited and used websites and sites by people who live and work in the US.
• A listing of the top 100 most used Internet sites.
• A list of the most popular Internet sites.

• A list of the most widely used Internet sites and sites by people who live in the US.
• A list of the most frequently visited websites by people who live in the US.

• A list of the most frequently visited websites by people who live in the US.
• A list of the most
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.4 s en servidor, 114.7 tok/s_

**15. Summarize in two sentences what a language model is.**

```text
The world is so wonderful,
The world is so beautiful,
The world is so beautiful.

The model is an excellent example of language-driven language models.

Languages

See also 
 English language models

References

External links

English (Spanish)
English (French)
English language models
English language models
English language models of the United States
English language models of the United States
```

_tokens_predicted=90 — paró antes del límite, 0.76 s en servidor, 118.4 tok/s_

**16. Write a haiku about the root of a tree.**

```text
OUTPORT COUNTY, a word search.

Purposes:

- To make a haiku about the roots of the trees.
- To make a haiku about the root of trees.

- To make a haiku about the roots of the trees.

- To make a haiku about the roots of the trees.

- To make a haiku about the roots of the trees.

- To make a haiku about the roots of the trees.

- To make a haiku about the roots of the trees.

- To make a haiku about the roots of the trees.

- To make a haiku about the roots of the trees.

- To make a ha
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.44 s en servidor, 111.5 tok/s_

**17. What is the capital of Spain? And of France?**

```text
It’s the capital of Spain.

---

As you can see, Spanish and French share many similarities. Both share many common features, such as:

* **Formal and informal language:** Spanish is a language that belongs to the Germanic languages and dialects. It uses informal language, such as "hello" or "favorite" (their own name), and informal language, like "good" or "bad".
* **Formal language:** Spanish follows a standard set of rules, such as using the standard verb conjugation and noun usage. This gives the verb its unique meaning, and it allows for more flexibility in the sentence structure.
* **Informal language:** Spanish follows a standard set of rules, such as using the verb conjugation and
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.37 s en servidor, 116.6 tok/s_

**18. Translate into Spanish: "The root of the model grows in English."**

```text
"The roots of the model grow in English."

References

External links

Spanish language models
Spanish language models
```

_tokens_predicted=27 — paró antes del límite, 0.24 s en servidor, 110.4 tok/s_

**19. Give me three tips for sleeping better.**

```text
To give me three tips for sleeping better.

This section covers three different ways that Spanish-English communication can be improved through effective use of voice and body language. By understanding these techniques, you can better tailor your communication style to your unique needs and goals.

**Listen Actively**

Have you ever tried to make your voice better? If so, you know that learning to speak is a natural part of the learning process. That's where listening actively comes in handy. It means paying attention to what you're saying and being able to absorb it in the moment.

Here's how to practice active listening:

1. Watch the movie or TV show (e.g., "Emotions") without looking directly at the screen.
2. Use
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.41 s en servidor, 113.3 tok/s_

**20. I know nothing about tokens. Explain it to me as if I were twelve.**

```text
The conversation is not over. What are you doing?
ROTC: I'm having a conversation about the relationship between my two kids. My friend, and I'm also using a friend's Spanish.

Discussion and evaluation
The two children (Jaime and Ibrahim) were in a high school English class, and were the only students to have ever been in a bilingual classroom. They were so upset that they didn't even know who was in the class, and they thought it was a mistake to ask them what was important. They were extremely impressed by the level of communication the children had in their language, and they were not impressed.

The children were very surprised when they started talking about their school. They had been very friendly when they first
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.43 s en servidor, 111.6 tok/s_

## Multiturno — temperature 0.8

### Español

**Turno 1 — usuario:** Hola.

```text
Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT:
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.36 s en servidor, 117.7 tok/s_

**Turno 2 — usuario:** ¿Puedes navegar por internet?

```text
Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT: Hola.

HOT:
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.86 s en servidor, 85.9 tok/s_

**Turno 3 — usuario:** ¿Y por qué?

```text
Hola.

```

_tokens_predicted=9 — paró antes del límite, 0.16 s en servidor, 55.6 tok/s_

**Turno 4 — usuario:** Gracias, adiós.

```text
Hola.

```

_tokens_predicted=9 — paró antes del límite, 0.16 s en servidor, 57.3 tok/s_

### English

**Turno 1 — usuario:** Hello.

```text
My name is.

Past
```

_tokens_predicted=17 — paró antes del límite, 0.14 s en servidor, 118.3 tok/s_

**Turno 2 — usuario:** Can you browse the internet?

```text
Yes.

Techniques

Follow a few simple steps:

1. Install the Google Chrome browser.
2. Click on the 'Chrome' tab in the browser window.
3. Click on the 'Chrome' tab on the window where you want to visit the site.
4. Click on the 'Chrome browser icon' button.
5. Click on the 'Chrome browser icon'.
6. Click on the 'Chrome browser icon'.

```

_tokens_predicted=109 — paró antes del límite, 0.95 s en servidor, 114.4 tok/s_

**Turno 3 — usuario:** And why?

```text
The Internet is a vast web, so the most important thing you need is to learn how to use it. You don't have to be a computer scientist to learn it. You need to learn it.

The following is a list of some of the most common Internet terms used in the world:

Internet Protocol

IP protocol

Internet Protocol

Internet Protocol

Internet Protocol

The following is a list of some basic terms that can be used when you are writing a blog:

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

IP Protocol

IP Protocol

Internet Protocol

Internet Protocol

IP Protocol

Internet Protocol

Internet Protocol

Internet Protocol

```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 1.85 s en servidor, 86.5 tok/s_

**Turno 4 — usuario:** Thanks, goodbye.

```text
My name is.

IP Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol

Internet Protocol
```

_tokens_predicted=160 — **agotó max_tokens: no paró**, 2.15 s en servidor, 74.3 tok/s_

## Valoración breve (antes del ajuste)

Esto es el **antes**: el modelo base sin ajuste por instrucciones
(`instruction_tuned: false` según la propia API). Se comporta como lo que
es, un continuador de documentos que nunca vio una conversación: eco de
la pregunta, cola de artículo tipo Wikipedia («Enlaces externos» /
«References» / «External links») y bucles. No es un fallo inesperado; es
exactamente la línea base que el SFT debe mover.

Por los criterios del plan §6, en greedy:

- **(a) Responde a lo pedido en el idioma pedido:** el idioma, en
  general, sí lo respeta (contesta en español a lo español y en inglés a
  lo inglés, señal de que el bilingüismo base está ahí), pero responder a
  lo pedido, casi nunca: repite la pregunta (5, 6, 9, 20), la parafrasea
  (10, 16) o se va a un documento inventado (11, 15, 19). Solo la 4
  («No, no.») es una respuesta pertinente y correcta, y la 14 («Yes, I
  have a browser.») responde en forma pero con contenido falso.
- **(b) Para sin inventar turnos:** 10 de 20 respuestas greedy agotan los
  160 tokens sin parar (1, 2, 8, 11, 12, 15, 16, 18, 19, 20). Las que
  paran pronto lo hacen tras un eco o una frase suelta, no tras completar
  una respuesta. No inventa turnos de usuario como tales, pero sí
  secciones de documento («2.3.1 Understanding the Role of the User»).
- **(c) Sin bucles:** bucles claros en greedy en 1 («Hola, soy un usuario
  de…»), 2 («No, no, no…») y en las colas repetidas de 8, 10, 12, 15, 16,
  18, 19 y 20 («Sistemas de escritura de…», «Spanish-language models»…).
- **(d) Contenido no disparatado:** identidad **0 de 4** (1, 2, 11 y 12 no
  dicen qué es ni quién lo creó); en la identidad extendida, parámetros
  mal en ES y EN («1.000», «1.0»), internet bien en ES (4) y mal en EN
  (14: dice que tiene navegador). Capitales: la 7 no nombra ninguna y la
  17 dice que la capital de España es Barcelona. Traducciones: la 8 no
  traduce y la 18 da una versión inglesa recortada en vez de española.

Resumen greedy frente al umbral del plan (≥16/20 en (a)+(b) e identidad
4/4 tras el SFT): **(a)+(b) en forma, 2/20** (preguntas 4 y 14), de las
que solo **1/20 es plenamente aceptable** (la 4, porque la 14 es falsa);
**identidad 0/4**. A temperature 0.8 hay más variedad y menos eco literal
(9/20 agotan los 160 tokens), pero el patrón es el mismo: continuación de
documento, autores inventados (2), datos falsos y bucles (16, 20).

Multiturno: en ES greedy se queda clavado en «Hola.» los cuatro turnos
(no mantiene la conversación, aunque para); en EN greedy deriva a
secciones de manual y solo la despedida suena a respuesta. A 0.8, ES cae
en el bucle «HOT: Hola.» y EN da instrucciones para navegar, justo lo
contrario de su límite real. Ninguna de las cuatro conversaciones
mantiene el turno de forma útil: es el comportamiento esperado del base
y el que el ajuste debe corregir.
