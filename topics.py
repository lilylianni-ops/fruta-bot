"""Catalogo de temas de datos reales por serie. Cada tema: categoria|dato de partida (bien establecido, nivel enciclopedia).
El LLM construye una microhistoria inventada ORIGINAL alrededor del dato; no se copian guiones ni titulos de otros canales."""

RAW = {
    "datos_raros": """
ingenieria|Los rascacielos se balancean un poco con el viento a propósito, y péndulos gigantes los estabilizan
ingenieria|Venecia está construida sobre millones de pilotes de madera clavados en el fondo de la laguna
ingenieria|El Canal de Panamá sube los barcos con esclusas llenas de agua, sin bombas
ingenieria|El Panteón de Roma tiene una cúpula de hormigón sin acero que lleva casi 1900 años en pie
ingenieria|Las tuneladoras excavan túneles y van colocando anillos de concreto detrás de ellas
ingenieria|Los puentes colgantes reparten el peso con cables hasta las torres y los anclajes
ingenieria|Las presas de arco empujan el peso del agua hacia las paredes del cañón gracias a su curva
ingenieria|Los pararrayos no atraen rayos, ofrecen un camino seguro hacia la tierra
ingenieria|Las carreteras tienen peralte en las curvas para que los coches no se salgan
ingenieria|Los aviones tienen ventanas redondeadas porque las esquinas cuadradas concentran el esfuerzo
ingenieria|Los cables de alta tensión cuelgan más en verano y menos en invierno
ingenieria|Los edificios en zonas de terremotos pueden usar aisladores que los separan del suelo
ingenieria|El túnel bajo el Canal de la Mancha une Reino Unido y Francia por debajo del mar
ingenieria|Los arcos funcionan porque empujan las piedras unas contra otras
ingenieria|Los barcos de acero flotan porque desplazan más agua de la que pesan
ingenieria|Las pistas de aterrizaje se numeran según la dirección de la brújula
ingenieria|Los ascensores usan contrapesos para gastar menos energía
ingenieria|Las tapas de alcantarilla son redondas para que no se caigan por el hueco
ingenieria|El acueducto de Segovia lleva siglos transportando agua sin cemento entre sus piedras
ingenieria|Los molinos de viento modernos giran sus palas según la dirección del viento
ingenieria|Los faros usan lentes de Fresnel para enviar la luz muy lejos con poco material
ingenieria|Los trenes de alta velocidad tienen curvas muy suaves para ir rápido con comodidad
ingenieria|Los puentes levadizos se levantan con contrapesos para dejar pasar barcos
ingenieria|Las torres de enfriamiento de las centrales sueltan vapor de agua, no humo
fisica|El sonido no viaja en el vacío del espacio porque no hay aire que lo lleve
fisica|Un rayo es mucho más caliente que la superficie del Sol
fisica|La luz del Sol tarda unos 8 minutos en llegar a la Tierra
fisica|El hielo flota porque al congelarse el agua ocupa más espacio
fisica|Los aviones vuelan porque las alas desvían el aire hacia abajo
fisica|En la Luna una pluma y un martillo caen a la misma velocidad
fisica|Los imanes siempre tienen dos polos; si los partes, cada trozo tiene los suyos
fisica|El arcoíris es luz del Sol separada en colores por las gotas de lluvia
fisica|Los fuegos artificiales tienen colores por los metales que se queman
fisica|La sal baja el punto de congelación del agua, por eso se echa en las carreteras
fisica|El eco es sonido que rebota en una superficie y vuelve a nuestros oídos
fisica|El agua hierve a menos temperatura en la montaña porque hay menos presión
fisica|Una gota de agua en el espacio se hace una esfera casi perfecta
fisica|Los cohetes avanzan empujando gas hacia atrás, no necesitan aire para impulsarse
fisica|El cielo es azul porque el aire dispersa más la luz azul del Sol
fisica|Los atardeceres son rojizos porque la luz atraviesa más atmósfera
fisica|El trueno se oye después del rayo porque el sonido es mucho más lento que la luz
fisica|La electricidad estática hace que el pelo se levante al frotar un globo
fisica|Los globos aerostáticos suben porque el aire caliente es menos denso
fisica|Un satélite en órbita cae todo el tiempo, pero avanza tan rápido que falla el suelo
fisica|El microondas calienta moviendo las moléculas de agua de la comida
fisica|Las burbujas de jabón muestran colores por la interferencia de la luz
fisica|El diamante y el grafito del lápiz son carbono con distinta estructura
fisica|Un espejo cóncavo puede hacer que veas tu imagen al revés
historia|Los romanos tenían calefacción por el suelo llamada hipocausto
historia|La Gran Muralla China se construyó durante muchos siglos, no de una sola vez
historia|Los vikingos llegaron a América siglos antes que Colón
historia|El papel se inventó en China hace casi 2000 años
historia|Las pirámides de Egipto fueron las construcciones más altas del mundo durante milenios
historia|Los romanos construyeron calzadas tan sólidas que algunas se siguen usando
historia|El Imperio Inca usaba cuerdas con nudos llamadas quipus para llevar cuentas
historia|Los primeros Juegos Olímpicos de la antigua Grecia se celebraban en Olimpia
historia|Los mayas crearon un calendario muy preciso y usaron el cero
historia|El Titanic tenía botes salvavidas para menos personas de las que viajaban
historia|La imprenta de Gutenberg hizo los libros mucho más baratos en el siglo XV
historia|El Coliseo romano podía cubrirse con grandes toldos para dar sombra
historia|La Revolución Industrial llevó el vapor a las fábricas y los trenes
historia|El faro de Alejandría fue una de las siete maravillas del mundo antiguo
historia|Los chinos usaron la brújula de aguja magnética hace muchos siglos
historia|Los aztecas construyeron Tenochtitlan sobre un lago con canales y chinampas
historia|Los egipcios usaban rampas y trineos para mover enormes bloques
historia|Machu Picchu está construido en lo alto de los Andes con piedras encajadas sin mortero
historia|Los antiguos romanos tenían baños públicos con agua caliente y fría
historia|La Biblioteca de Alejandría guardó una enorme cantidad de rollos en la antigüedad
naturaleza|El Amazonas es el río con más caudal del mundo
naturaleza|La Fosa de las Marianas es el punto más profundo conocido del océano
naturaleza|El desierto del Sahara a veces tiene nieve en sus montañas
naturaleza|La Antártida es el continente más seco y frío
naturaleza|Los volcanes pueden formar islas nuevas como Surtsey en Islandia
naturaleza|Los árboles comparten nutrientes por redes de hongos en el suelo
naturaleza|Las auroras ocurren cuando partículas del Sol chocan con la atmósfera
naturaleza|Gran parte del oxígeno de la Tierra viene del océano gracias a las algas
naturaleza|Los glaciares son ríos de hielo que se mueven muy despacio
naturaleza|Los arrecifes de coral son formados por animales diminutos
naturaleza|El Monte Everest sigue creciendo unos milímetros cada año
naturaleza|Las cuevas forman estalactitas goteando agua con minerales durante miles de años
naturaleza|Los tsunamis viajan muy rápido en mar abierto pero casi no se notan
naturaleza|El Salar de Uyuni en Bolivia parece un espejo gigante cuando llueve
naturaleza|Los cañones se forman cuando el agua corta la roca durante millones de años
naturaleza|Los géiseres lanzan agua caliente cuando el agua subterránea hierve bajo presión
naturaleza|Las dunas se mueven empujadas por el viento
naturaleza|El Mar Muerto es tan salado que las personas flotan con facilidad
naturaleza|Los rayos pueden caer más de una vez en el mismo lugar
cuerpo|El corazón late unas 100000 veces al día
cuerpo|El cuerpo adulto tiene unos 206 huesos
cuerpo|La piel es el órgano más grande del cuerpo
cuerpo|El estómago produce ácido fuerte pero lo protege una capa de moco
cuerpo|Parpadeamos varias veces por minuto para mantener los ojos húmedos
cuerpo|El cerebro usa alrededor del 20% de la energía del cuerpo
cuerpo|Las huellas dactilares de cada persona son únicas
cuerpo|El esmalte de los dientes es de lo más duro del cuerpo
cuerpo|El hipo es una contracción del diafragma
cuerpo|El cuerpo humano es más de la mitad agua
cuerpo|Los pulmones tienen millones de alvéolos para intercambiar oxígeno
cuerpo|Los huesos más pequeños del cuerpo están en el oído
cuerpo|Los glóbulos rojos llevan oxígeno por la sangre
cuerpo|La lengua tiene papilas que ayudan a distinguir sabores
cuerpo|Los huesos están vivos y se renuevan con el tiempo
objetos|El código de barras se lee por la diferencia entre franjas claras y oscuras
objetos|Los lápices llevan grafito, no plomo
objetos|El teclado QWERTY se diseñó para evitar que las barras de las máquinas se atascaran
objetos|Los Post-it nacieron de un pegamento que no pegaba bien
objetos|La cremallera se popularizó a principios del siglo XX
objetos|Las monedas tienen bordes con estrías para dificultar las falsificaciones
objetos|Los vasos de espuma aíslan porque tienen burbujas de aire
objetos|El velcro se inspiró en las semillas de bardana que se pegaban a la ropa
objetos|Las pilas guardan energía química y la convierten en electricidad
objetos|Las llaves tienen cortes únicos que mueven los pines de la cerradura
objetos|Los relojes de arena miden el tiempo con el paso constante de granos
objetos|Las bombillas LED gastan mucha menos energía que las de filamento
objetos|El papel de lija tiene granos duros que pulen la madera
objetos|Los cristales de las gafas pueden doblar la luz para corregir la visión
objetos|Los termos mantienen el calor porque tienen vacío entre dos paredes
""",
    "animales_curiosos": """
aves|Los colibríes pueden volar hacia atrás y quedarse quietos en el aire
aves|Los pingüinos emperador se juntan en grupo para calentarse
aves|Los búhos giran la cabeza muchísimo porque tienen vértebras especiales
aves|Los cuervos pueden usar herramientas y recordar caras
aves|Los gansos vuelan en V para ahorrar energía
aves|Los pelícanos almacenan peces en una bolsa de la mandíbula
aves|El albatros puede planear durante horas casi sin aletear
aves|Los pájaros carpinteros golpean los árboles muchas veces por segundo
aves|Los flamencos son rosados por los pigmentos de lo que comen
aves|Los pavos reales abren la cola para atraer pareja
aves|Los avestruces corren más rápido que cualquier otra ave
aves|Las golondrinas migran miles de kilómetros cada año
mamiferos|Los elefantes se comunican con sonidos muy graves que viajan por el suelo
mamiferos|Las jirafas tienen siete vértebras en el cuello, igual que los humanos
mamiferos|Los delfines duermen con la mitad del cerebro despierta
mamiferos|Los koalas duermen muchas horas porque comen hojas poco energéticas
mamiferos|Los murciélagos usan el eco para ubicarse en la oscuridad
mamiferos|Los perezosos se mueven despacio y su pelo puede tener algas
mamiferos|Las nutrias se agarran de las manos al dormir para no separarse
mamiferos|Los canguros no pueden caminar hacia atrás con facilidad
mamiferos|Los osos polares tienen la piel negra bajo su pelaje blanco
mamiferos|Los perros tienen un olfato miles de veces más sensible que el humano
mamiferos|Las ballenas azules son los animales más grandes que han existido
mamiferos|Los armadillos pueden enrollarse en bola para protegerse
mamiferos|Los manatíes comen plantas acuáticas y son parientes lejanos de los elefantes
mamiferos|Los caballos pueden dormir de pie gracias a un mecanismo de las patas
mamiferos|Los gatos ronronean con vibraciones que salen de su garganta
mar|Los pulpos tienen tres corazones y sangre azul
mar|Las medusas no tienen cerebro ni corazón
mar|En los caballitos de mar el macho lleva los huevos en una bolsa
mar|Las estrellas de mar pueden regenerar un brazo perdido
mar|Los tiburones tienen un esqueleto de cartílago, no de huesos
mar|Las tortugas marinas vuelven a poner huevos a las playas donde nacieron
mar|Los peces payaso viven entre anémonas que los protegen
mar|Las rayas son parientes de los tiburones
mar|Los cangrejos caminan de lado por la forma de sus patas
mar|Los peces globo se inflan con agua para parecer más grandes
mar|Los salmones nadan contra corriente para volver al río donde nacieron
mar|Las orcas cazan en grupo y cada manada tiene sus propios sonidos
mar|Los pulpos pueden cambiar de textura y de color para camuflarse
mar|Los erizos de mar se mueven con muchos pies tubulares
mar|Los camarones pistola crean burbujas que hacen un chasquido muy fuerte
insectos|Las hormigas pueden cargar objetos muchas veces su propio peso
insectos|Las abejas se comunican con un baile para indicar dónde hay flores
insectos|Las mariposas prueban sabores con las patas
insectos|Las luciérnagas hacen luz casi sin calor con una reacción química
insectos|Los grillos cantan frotando sus alas
insectos|Las libélulas son excelentes cazadoras en el aire
insectos|La seda de las arañas es muy resistente para lo delgada que es
insectos|Los escarabajos peloteros pueden orientarse con la Vía Láctea
insectos|Las termitas construyen termiteros con ventilación natural
insectos|Las abejas obreras viven pocas semanas en verano
reptiles|Los camaleones cambian de color por su estado y la temperatura, no solo para esconderse
reptiles|Las tortugas pueden vivir más de 100 años
reptiles|Las serpientes huelen con la lengua
reptiles|Los cocodrilos abren la boca para regular su temperatura
reptiles|Los geckos caminan por paredes gracias a millones de pelos diminutos en sus patas
reptiles|Los dragones de Komodo son los lagartos más grandes del mundo
reptiles|Las ranas respiran en parte por la piel
reptiles|Los ajolotes pueden regenerar partes del cuerpo
reptiles|Las iguanas toman el sol para calentarse
curiosidades|Los castores construyen presas que cambian el curso de los ríos
curiosidades|Las gaviotas dejan caer almejas para romperlas
curiosidades|Los lobos aúllan para comunicarse a larga distancia
curiosidades|Cada cebra tiene un patrón de rayas único
curiosidades|Los pandas comen bambú casi todo el día
curiosidades|Los zorros del Ártico cambian el color de su pelaje con las estaciones
curiosidades|Los camellos guardan grasa en las jorobas, no agua
curiosidades|Los suricatas se turnan para vigilar mientras otros comen
curiosidades|Las tortugas gigantes de Galápagos pueden vivir muchos años
curiosidades|Los topos cavan túneles con patas en forma de pala
curiosidades|Los murciélagos que comen fruta ayudan a esparcir semillas
curiosidades|Los loros pueden imitar sonidos que escuchan
curiosidades|Los cangrejos ermitaños cambian de caparazón al crecer
curiosidades|Los lémures de Madagascar viven de forma natural solo en esa isla
curiosidades|Los jaguares son excelentes nadadores
""",
    "inventos_locos": """
comunicacion|El teléfono fue patentado por Alexander Graham Bell en 1876
comunicacion|El telégrafo enviaba mensajes por cable con pulsos eléctricos
comunicacion|La radio permitió enviar voz por el aire con ondas electromagnéticas
comunicacion|Las primeras fotografías necesitaban muchas horas de exposición
comunicacion|El código Morse usa puntos y rayas para cada letra
comunicacion|Los primeros teléfonos móviles pesaban más de un kilo
comunicacion|Internet nació como una red para conectar computadoras de universidades
comunicacion|El primer correo electrónico se envió en 1971
comunicacion|Las señales de humo servían para avisar a larga distancia
comunicacion|Las palomas mensajeras se usaron durante siglos para llevar mensajes
transporte|Los hermanos Wright hicieron el primer vuelo con motor en 1903
transporte|La bicicleta primitiva no tenía pedales y se impulsaba con los pies
transporte|El ferrocarril cambió el comercio con trenes de vapor
transporte|Los primeros coches eléctricos existían antes que los de gasolina
transporte|El submarino usa tanques de lastre para sumergirse y subir
transporte|Leonardo da Vinci dibujó un paracaídas siglos antes de que existieran los aviones
transporte|Los hermanos Montgolfier hicieron volar un globo aerostático en 1783
transporte|El primer semáforo se instaló en Londres en 1868
transporte|La rueda es una de las invenciones más antiguas de la humanidad
transporte|Los hovercraft flotan sobre un colchón de aire
cocina|El microondas se descubrió por casualidad cuando una chocolatina se derritió
cocina|El refrigerador usa un gas que se evapora para enfriar
cocina|Las papas fritas en bolsa se atribuyen a un chef en el siglo XIX
cocina|El cono de helado se popularizó en una feria de Estados Unidos en 1904
cocina|La olla a presión cocina más rápido porque sube la temperatura de ebullición
cocina|La lata de conservas se inventó antes que el abrelatas
cocina|El pan de molde en rebanadas se vende desde 1928
cocina|Los palillos chinos se usan hace más de 3000 años
hogar|La bombilla de Edison hizo práctica la luz eléctrica
hogar|La lavadora cambió la vida en casa en el siglo XX
hogar|El aire acondicionado se inventó para controlar la humedad en una imprenta
hogar|El ascensor con freno de seguridad hizo posibles los rascacielos
hogar|Las gafas se inventaron en Italia hace unos 700 años
hogar|El paraguas ya existía en la antigua China
hogar|El termostato mantiene la temperatura abriendo y cerrando un circuito
hogar|La aspiradora nació con modelos grandes y ruidosos
ciencia|La penicilina se descubrió cuando un moho frenó a unas bacterias en una placa
ciencia|El microscopio permitió ver células por primera vez en el siglo XVII
ciencia|El telescopio de Galileo mostró las lunas de Júpiter
ciencia|La brújula usa el campo magnético de la Tierra
ciencia|La máquina de vapor impulsó fábricas y trenes
ciencia|La pila de Volta fue la primera batería
ciencia|Los rayos X se descubrieron por accidente en 1895
ciencia|La vacuna contra la viruela fue la primera de la historia
juegos|El yoyó existe desde hace siglos
juegos|El cubo de Rubik se inventó en Hungría en 1974
juegos|Los bloques de construcción de plástico se hicieron populares en el siglo XX
juegos|Pong fue uno de los primeros videojuegos populares en los años setenta
juegos|Las canicas se usaban en la antigüedad
juegos|El ajedrez nació en la India hace más de 1000 años
juegos|Las cometas se inventaron en China hace más de 2000 años
juegos|La pelota de goma llegó de Mesoamérica a Europa
sonido|El gramófono grababa el sonido en discos
sonido|La guitarra eléctrica usa imanes para convertir vibraciones en señal
sonido|El micrófono convierte vibraciones del aire en electricidad
sonido|El piano nació en Italia a principios del siglo XVIII
sonido|Los audífonos usan un imán y una bobina para producir sonido
sonido|El metrónomo marca el ritmo con un péndulo
sonido|La caja de música usa un cilindro con púas que golpean láminas
""",
    "espacio_curioso": """
planetas|Venus gira al revés que casi todos los planetas
planetas|Un día en Venus dura más que un año en Venus
planetas|Júpiter tiene una gran tormenta llamada la Gran Mancha Roja
planetas|Saturno es tan poco denso que flotaría en agua en un océano imaginario gigante
planetas|Marte parece rojo por el óxido de hierro de su suelo
planetas|Urano gira casi de costado
planetas|Neptuno tiene vientos muy fuertes
planetas|Mercurio es el planeta más cercano al Sol pero no el más caliente
planetas|Los anillos de Saturno son de hielo y roca
planetas|El Monte Olimpo de Marte es el volcán más grande conocido del sistema solar
planetas|Plutón fue clasificado como planeta enano en 2006
planetas|En Marte hay estaciones como en la Tierra
planetas|Titán, luna de Saturno, tiene lagos de metano líquido
planetas|La Tierra es el único planeta conocido con vida
luna_sol|La Luna se aleja de la Tierra unos centímetros al año
luna_sol|La misma cara de la Luna siempre mira a la Tierra
luna_sol|Los eclipses solares ocurren cuando la Luna tapa el Sol
luna_sol|El Sol contiene casi toda la masa del sistema solar
luna_sol|Las manchas solares son zonas más frías del Sol
luna_sol|Las mareas se deben en gran parte a la gravedad de la Luna
luna_sol|Las huellas de los astronautas en la Luna durarán mucho tiempo
luna_sol|La Luna no tiene atmósfera y sus temperaturas cambian muchísimo
luna_sol|La luz de la Luna es luz del Sol reflejada
luna_sol|El Sol es una estrella mediana
estrellas|La Vía Láctea es nuestra galaxia, con cientos de miles de millones de estrellas
estrellas|Algunas estrellas que vemos ya no existen por la distancia que recorre su luz
estrellas|Las estrellas parpadean por la atmósfera
estrellas|Un año luz es la distancia que recorre la luz en un año
estrellas|Las estrellas fugaces son pequeños trozos de roca que se queman en la atmósfera
estrellas|Los agujeros negros tienen una gravedad tan fuerte que ni la luz escapa
estrellas|Las nebulosas son nubes de gas donde nacen estrellas
estrellas|Betelgeuse es una estrella gigante roja en la constelación de Orión
estrellas|La estrella Polar apunta cerca del norte
estrellas|Las constelaciones son figuras imaginarias formadas por estrellas
naves|El Voyager 1 es el objeto humano más lejano de la Tierra
naves|La Estación Espacial Internacional da una vuelta a la Tierra cada 90 minutos
naves|Los astronautas flotan porque están en caída libre constante
naves|El telescopio James Webb observa luz infrarroja
naves|Los cohetes tienen etapas que se sueltan al gastar el combustible
naves|El Apolo 11 llevó a las primeras personas a la Luna en 1969
naves|Los rovers de Marte exploran con ruedas y paneles solares
naves|Laika fue el primer animal en orbitar la Tierra
naves|El telescopio Hubble lleva décadas tomando fotos del universo
naves|Los trajes espaciales protegen de temperaturas extremas y de la falta de aire
naves|En el espacio los astronautas se atan para dormir y no flotar por la nave
cosmos|El universo se está expandiendo
cosmos|Los cometas tienen una cola que apunta lejos del Sol
cosmos|Los asteroides son restos rocosos de la formación del sistema solar
cosmos|El cinturón de asteroides está entre Marte y Júpiter
cosmos|Un meteorito es un trozo de roca espacial que llega a la superficie
cosmos|La Tierra gira sobre su eje una vez al día
cosmos|La Tierra tarda un año en dar la vuelta al Sol
cosmos|Las estaciones ocurren porque el eje de la Tierra está inclinado
cosmos|La gravedad de la Tierra mantiene la atmósfera pegada al planeta
cosmos|La atmósfera quema muchos meteoritos antes de que lleguen al suelo
""",
}


def topics(series):
    out = []
    for line in RAW.get(series, "").strip().splitlines():
        cat, _, text = line.partition("|")
        if text.strip():
            out.append((cat.strip(), text.strip()))
    return out


def total():
    return sum(len(topics(k)) for k in RAW)
