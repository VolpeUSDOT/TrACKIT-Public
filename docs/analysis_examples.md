# Analysis Examples

## Corning, AR: Corning Bypass
The Corning Bypass project is a 4.1-mile rural project that will create a four-lane divided highway for the future I-57 corridor. Its purpose is to improve traffic flow by rerouting traffic around Corning and is a key step in closing a 42-mile gap in I-57. Major changes made to the network included removing connections for a footpath and a county road that are intersected by the project and adding the Corning Bypass, a two-way motorway, to the northwest of Corning.

TrACKIT results show that residents located southwest and northeast of the project could expect to experience improved access to parks, natural areas, and faith-based organizations. This outcome aligns with expectations, given the project’s southwest-northeast orientation and the quicker detour route around Corning. However, one Census block just south of the project saw a slight decrease in access due to the loss of a county road connection as a result of the project.

<img src="./media/case_study_corning_ar.png" alt="Corning Bypass: Choropleth map of vehicle access changes within 45 minute travel time" style="border: 1.5px solid black;">

*Corning Bypass Project: Vehicle access changes within 45-minute travel time*

## Atlanta, GA: Urban travel network changes
This scenario models changes to the street network to reflect a potential highway cap park, the addition of protected bike infrastructure, a two-way street conversion, and street reconnections. OSM data for this project area was well defined for vehicle, pedestrian, and bicycle traffic.

TrACKIT results show significant gains in low-stress bicycle access to health services. These results reflect the project’s addition of protected bike lanes. These improvements, driven by the project’s addition of protected bike lanes, are evident at the 10-, 15-, and 30-minute travel time thresholds. These benefits increase progressively as the travel time threshold expands.

<img src="./media/case_study_atlanta_ga.png" alt="Atlanta, GA choropleth maps showing low-stress bicycle acess to health services for 10, 15, and 30-minute travel times" style="border: 1.5px solid black;">

*Atlanta, GA: Low-stress bicycle access to health services*

## Lincoln, IL: Low-stress pedestrian access to schools
This scenario looked at changes aimed at improving low-stress pedestrian access to educational facilities in Lincoln, IL. Interventions included new pedestrian infrastructure and pedestrian-friendly upgrades to existing travel network links, with most changes concentrated along four corridors on the western edge of downtown Lincoln. 

TrACKIT results show that an average resident could expect to see an improvement in the number of educational facilities accessible via low-stress pedestrian routes in a 30-60 minute travel time window.

<img src="./media/case_study_lincoln_il.png" alt="Lincoln, IL increase travel time threshold line chart showing improvement in low-stress pedestrian access to educational facilities at travel time thresholds from 5-60 minutes" style="border: 1.5px solid black;">

*Lincoln, IL: Increase in the number of educational facilities accessible to an average resident via low-stress pedestrian routes at various travel time thresholds*



## Frankfort, KY: Holmes Street Corridor with manual edits to supplement OSM data
The Holmes Street Corridor project proposes to reconfigure Holmes Street in Frankfort, KY to improve accessibility for pedestrians and cyclists. The existing roadway, which has no bike lanes and limited sidewalks, would be reconfigured with safe pedestrian crossings and bike facilities.

The existing data available from OpenStreetMap for Frankfort, KY, are limited. Therefore, manual edits were made to the base dataset to supplement the OSM data and correctly account for existing roadway infrastructure and the current locations of low stress links for pedestrians and cyclists. Additional POIs were also added to supplement the existing OSM data, including several churches and dollar stores. After enhancing the baseline travel network data, manual edits to the scenario network modeled the planned upgrades to Holmes Street to add low-stress pedestrian and bike infrastructure.

TrACKIT results indicate benefits for pedestrian and bicycle access on low stress networks to amenities like restaurants, educational facilities, and parks. The improvement in access is particularly noticeable for both 15- and 30-minute travel times on the low-stress bicycle network. Restaurants and parks show the greatest improvement in access overall, with educational facilities and civic institutions also becoming more accessible to an average resident.

<img src="./media/case_study_frankfort_ky.png" alt="Lollipop chart showing to what extent Frankfort, KY residents could expect to see an increase in POI counts reachable by low-stress bicycle network" style="border: 1.5px solid black;">

*Frankfort, KY: Change in the number of POIs accessible to the average resident within 5, 10, 15, and 30 minutes of travel on the low-stress bicycle network*


## Missoula, MT: Bridging access to new destinations
This scenario examined the effect of adding a new bike/pedestrian facility across an existing railroad bridge just west of downtown Missoula, MT. The retrofitted bridge would connect two existing trail networks in Missoula: the Milwaukee Trail and the Bitterroot Trail.

TrACKIT results show that a large proportion of residents in the study area could expect increased access to destinations within 15-minutes on low-stress bike routes across all point of interest categories examined.

<img src="./media/case_study_missoula_mt.png" alt="Missoula, MT population horizontal stacked bar chart showing access improvements for residents in all POI categories" style="border: 1.5px solid black;">

*Missoula, MT: Number of residents who can expect an increase in 15-minute low-stress bike access across a range of point of interest categories*


## Cincinnati, OH & Covington, KY: Bridge closure impacts to access
This scenario examines the potential access impacts to residents of downtown Cincinnati and Covington in the event of a bridge closure to the Brent Spencer Bridge. The study area focuses on populated Census Blocks proximate to the bridge; Census Blocks with no residents are automatically excluded from the analysis.

TrACKIT results show that residents to the west of downtown Covington in particular could expect a significant decrease in the number of cultural facilities, public institutions, and parks and nature accessible within a 10- and 15-minute travel time by vehicle. This decrease in access, however, is no longer noticeable within the 30-minute travel time window. This suggests that residents may require longer travel times to reach the same number of destinations in the event of a bridge closure, but that the closure would likely not fundamentally prevent their access to these amenities if longer travel times are accounted for.

![Cincinnati, OH and Covington, KY decrease in access to parks and nature within 15-minute travel times by vehicle](./media/case_study_cincinnati_oh.png)

*Cincinnati, OH and Covington, KY: Change in access to parks and nature within 15-minute travel times by vehicle*

<img src="./media/case_study_cincinnati_oh_2.png" alt="Cincinnati, OH and Covington, KY travel time threshold line chart showing a decrease in access to various amenities in the 10- and 15-minute travel time windows, but return to original access levels in 30-minute travel time" style="border: 1.5px solid black;">

*Cincinnati, OH and Covington, KY: The average resident sees a decrease in access within the 10- and 15-minute travel time windows, but no impact to 30-minute travel time window*

## Oxford, OH: Bike and Pedestrian Master Plan
Oxford, OH is developing a [Bike and Pedestrian Master Plan](https://engage.kzf.com/oxford) that proposes improving existing bike lanes and building new bike lanes and multiuse paths on several corridors throughout the city. Development of the plan was partially funded by an FTA [Areas of Persistent Poverty Program](https://www.transit.dot.gov/grant-programs/areas-persistent-poverty-program) grant awarded to Butler County Regional Transit Authority (BCRTA). TrACKIT was used to model the proposed improvements and analyze how they affect access from 54 BCRTA bus stops to various points of interest. 

TrACKIT results show that if the plan is implemented, the average BCRTA bus stop would see a significant access increase within a 10-minute low-stress bike ride. This includes an average of two additional grocery stores, three additional K-12 schools, and 12 additional parks. The access increase is strongest for trips up to 15 minutes, with marginal effects beyond 30 minutes. Pedestrian benefits were more muted since most corridors slated for upgrades already feature sidewalks. Still, four bus stops would see increased pedestrian access to higher education facilities and six would see increased access to parks.

*This analysis was conducted by the U.S. DOT Volpe Center on behalf of the Federal Transit Administration to explore how TrACKIT can support transit-related use cases and planning. The results are modeled projections of potential access impacts. Because this analysis evaluates planned infrastructure, actual real-world outcomes may vary from these estimates.*

<img src="./media/fta_case_study_oxford_oh.png" alt="Lollipop charts showing the increase in reachable points of interest from Oxford, OH bus stops across 5, 10, 15, and 30-minute bike trips. Higher education and parks show the largest gains, while hospitals show minimal change." style="border: 1.5px solid black;">

*Oxford, OH: Change in the number of points of interest (POIs) accessible to the average BCRTA bus stop within 5, 10, 15, and 30 minutes of travel time on the low-stress bicycle network*

## Portland, OR: Eastside Park & Ride Planning Study
Located in the Portland, OR area, the [Eastside Park & Ride Transit-Oriented Development project](https://trimet.org/tod/pdf/eastside-park-and-ride-study.pdf) aims to transform two underutilized Park & Ride sites near MAX light rail stations into mixed-use developments. A planning study—funded in part by a 2022 FTA [Pilot Program for Transit-Oriented Development Planning](https://www.transit.dot.gov/TODPilot) grant awarded to the Tri-County Metropolitan Transportation District of Oregon (Tri-Met)- highlighted how these infill opportunities could increase transit ridership, provide housing, and improve community transportation. These planned improvements were modeled in TrACKIT and include new pedestrian and micromobility connections within the sites and updated sidewalk infrastructure along one site's perimeter.

TrACKIT results show that transit riders from the two MAX stations could expect moderate access gains on the low-stress bicycle network and minimal gains on the low-stress pedestrian network. Within a 10-minute low-stress bike ride, transit riders saw marginal access increases to restaurants, parks, and childcare facilities, while travel time to the nearest healthcare facilities decreased by roughly 8-10 seconds. Access opportunities primarily improved at the E 181st Ave stop, where the 10-minute low-stress bike travel shed expanded by 3.9% in area, largely extending toward the southeast.

*This analysis was conducted by the U.S. DOT Volpe Center on behalf of the Federal Transit Administration to explore how TrACKIT can support transit-related use cases and planning. The results are modeled projections of potential access impacts. Because this analysis evaluates planned infrastructure, actual real-world outcomes may vary from these estimates.*

<img src="./media/fta_case_study_portland_or.png" alt="Map of Portland's E 181st Ave stop showing the 10-minute low-stress bike travel shed before (light red) and after (light green) the project, highlighting newly reachable areas primarily to the southeast." style="border: 1.5px solid black;">

*Portland, OR: Expansion of the 10-minute low-stress bicycle travel shed at the E 181st Ave stop, highlighting newly accessible destinations (light green)*

## Philadelphia, PA: SEPTA Blossom at Bartram Complete Streets project
The [Blossom at Bartram project](https://wwww.septa.org/initiatives/trolley-modernization/blossom-at-bartram/) proposes a Complete Streets transformation in Southwest Philadelphia to enhance connectivity to and from SEPTA T5 light rail stations. This project was partially funded by an FTA [Helping Obtain Prosperity for Everyone (HOPE) Program](https://www.transit.dot.gov/grant-programs/areas-persistent-poverty-program) grant awarded to SEPTA in 2020, supplemented by local funding. The project’s network connectivity improvements were modeled in TrACKIT and includes intersection reconfigurations, separated bike lanes, and continuous sidewalks along multiple key corridors.

TrACKIT results show that transit riders could expect substantial access gains on the low-stress bicycle network. Within a 10-minute ride of SEPTA stations, thousands of daily transit riders would gain increased access to all five analyzed destination categories: retail, parks and nature, healthcare hospitals, grocery stores, and K-12 schools. Pedestrian connectivity saw neutral to mildly positive access impacts driven by the new sidewalk connections. However, while the project's intersection reconfigurations improve safety, they also caused result in slightly less direct routing for the general bike mode, adding 1.7 to 7.6 seconds of travel time and pushing certain destinations, including K-12 schools, just outside the 10- and 15-minute travel sheds.

*This analysis was conducted by the U.S. DOT Volpe Center on behalf of the Federal Transit Administration to explore how TrACKIT can support transit-related use cases and planning. The results are modeled projections of potential access impacts. Because this analysis evaluates planned infrastructure, actual real-world outcomes may vary from these estimates.*

<img src="./media/fta_case_study_philadelphia_pa.png" alt="Grid of 15 maps showing Philadelphia's baseline access by travel mode and point of interest type. Black lines mark the project area, showing how it connects low-access (light blue) areas to high-access (dark blue) areas" style="border: 1.5px solid black;">

*Philadelphia, PA: Baseline access levels across bike and pedestrian modes, illustrating how the Blossom at Bartram project helps to fill network gaps to connect lower-access neighborhoods to higher-access areas*


## Norfolk, VA: Exploring travel sheds
This test scenario explores a potential infrastructure addition in the northeast corner of Norfolk, VA. The visualization below provides a good example of TrACKIT's sensitivity to on-the-ground detail and variations in the travel network and surrounding topology, even for relatively small travel time thresholds.

TrACKIT results demonstrate expansion of the 10- and 15-minute travel shed areas accessible by bike. As expected, access improvements are concentrated to the west and southeast, following the potential alignment of the infrastructure addition shown in this test scenario. Note that travel shed expansion is naturally constrained by the inlets and water bodies on the eastern side of the map. 

Also note that travel sheds can appear "blobby". This is because TrACKIT generates travel sheds by identifying travel network nodes that are reachable within the selected travel time and then buffering them with the off-network walking distance that can be reached at walking speed to fully "use up" the specified travel time.

<img src="./media/case_study_hampton_roads.png" alt="Norfolk, VA travel sheds showing increased travel range to the west and southeast, following the orientation of the infrastructure addition" style="border: 1.5px solid black; width: 90%">

*Norfolk, VA: Change to 10-minute travel shed (original = gray fill, expanded = pink line) and 15-minute travel shed (original = green fill, expanded = blue line) accessible by bike*




