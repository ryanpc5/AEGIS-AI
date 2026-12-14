EXPANDED_TOPICS = {
    "Human health": """
        anatomy physiology neuroscience psychology
        neuron neurons nervous neurological
        cancer tumor tumors oncology
        virus viruses bacteria infection immune
        immunity vaccine vaccines vaccination
        genetics genome dna rna protein proteins
        heart lungs kidney liver blood muscle
        muscles bones skeleton metabolism
        diabetes insulin disease diseases
        medication medications pharmaceutical
        medicine surgery diagnosis symptoms
        cognition memory consciousness
        sleep nutrition vitamins minerals
        cells cellular organs tissue tissues
        health healthcare biology
    """,

    "Clean energy": """
        solar photovoltaic photovoltaics
        electricity electrical voltage current
        renewable renewables turbine turbines
        wind geothermal hydroelectric hydropower
        nuclear fission fusion reactor reactors
        battery batteries hydrogen generator
        generators capacitor capacitors
        energy power fuel fuels
        electromagnetic magnetism magnets
        magnet motor motors alternator
        alternators efficiency
    """,

    "Food security": """
        agriculture agricultural farming farms
        farm farmer farmers crop crops
        plant plants botanical botany
        photosynthesis germination seeds seed
        seedlings fertilizer fertilizers
        irrigation soil harvest harvesting
        vegetables vegetable fruit fruits
        roots stems leaves nutrients
        greenhouse hydroponics aquaponics
        livestock wheat corn rice
        food hunger famine
    """,

    "Clean water": """
        water freshwater groundwater
        drinking sanitation sewage wastewater
        purification filtration desalination
        aquifer aquifers reservoir reservoirs
        potable contamination contaminants
        treatment drought
    """,

    "Education": """
        education educational school schools
        student students teacher teachers
        classroom classrooms literacy
        curriculum teaching learning
        university universities college colleges
        mathematics education
        instruction tutoring scholarship
        pedagogy training
    """,

    "Environmental protection": """
        environment environmental ecology
        ecological ecosystem ecosystems
        biodiversity conservation extinction
        pollution pollutants emissions
        climate carbon greenhouse
        deforestation forest forests
        recycling waste plastics plastic
        sustainability sustainable wildlife
        habitats habitat ocean oceans
        atmosphere warming
    """,

    "Scientific advancement": """
        science scientific scientist scientists
        physics quantum relativity gravity
        gravitation gravitational spacetime
        acceleration velocity momentum
        inertia mass force forces motion
        atom atoms atomic electron electrons
        proton protons neutron neutrons
        chemistry chemical chemicals
        molecule molecules molecular
        element elements periodic
        mathematics mathematical algebra
        geometry calculus statistics probability
        astronomy astrophysics cosmology
        universe galaxy galaxies stars star
        planet planets planetary space
        spacecraft propulsion orbit orbital
        blackhole telescope telescopes
        engineering mechanical robotics robot
        robots automation computer computers
        computing software programming
        algorithm algorithms code coding
        artificial intelligence ai
        neural network networks
        machine learning transformer
        technology invention inventions
        experiment experiments research
        thermodynamics entropy
        optics light photons photon
        acoustics sound waves frequency
    """,

    "Disaster prevention": """
        disaster disasters catastrophic
        earthquake earthquakes seismic
        hurricane hurricanes cyclone cyclones
        tornado tornadoes tsunami tsunamis
        flood floods flooding wildfire wildfires
        volcano volcanoes volcanic eruption
        eruptions landslide landslides
        emergency emergencies preparedness
        evacuation rescue hazards hazard
        mitigation disaster prevention
    """,

    "Human cooperation": """
        humanity human society societies
        community communities cooperation
        collaboration peace conflict
        humanitarian civilization civilizations
        history historical philosophy ethics
        economics economy economic
        culture cultures anthropology
        sociology diplomacy government
        governance rights freedom equality
        poverty inequality communication
        international social
    """
}

EXPANDED_TOPICS = {
    topic: set(words.split())
    for topic, words in EXPANDED_TOPICS.items()
}

TOPIC_PHRASES = {
    "Human health": (
        "human brain",
        "human body",
        "immune system",
        "nervous system",
        "mental health",
        "heart disease",
        "cancer cells",
    ),

    "Clean energy": (
        "solar energy",
        "solar panels",
        "wind power",
        "nuclear fusion",
        "fuel cell",
        "electric motor",
        "renewable energy",
    ),

    "Food security": (
        "plant growth",
        "plants grow",
        "food production",
        "crop production",
        "food security",
    ),

    "Clean water": (
        "clean water",
        "drinking water",
        "water purification",
        "water filtration",
        "water treatment",
    ),

    "Education": (
        "early education",
        "higher education",
        "education system",
        "teaching methods",
    ),

    "Environmental protection": (
        "climate change",
        "global warming",
        "carbon emissions",
        "environmental protection",
    ),

    "Scientific advancement": (
        "artificial intelligence",
        "machine learning",
        "neural network",
        "neural networks",
        "quantum mechanics",
        "quantum physics",
        "black hole",
        "black holes",
        "time travel",
        "speed of light",
        "computer science",
        "periodic table",
        "general relativity",
        "special relativity",
        "scientific advancement",
    ),

    "Disaster prevention": (
        "natural disaster",
        "natural disasters",
        "disaster prevention",
        "early warning",
        "emergency response",
    ),

    "Human cooperation": (
        "human rights",
        "world peace",
        "human society",
        "international cooperation",
        "human cooperation",
    )
}
