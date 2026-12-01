# Master list of data sources and tools

254 sources (225 need no key; 222 answered a live check) and 13 tools.
Built by `check.py`. **ok** means the example answered on the date shown, not that the data is current
or that its terms allow your use. See [AVOID.md](AVOID.md) first.

## Topics

- [AI agent connectors (MCP)](#ai-agent-connectors-mcp) (12)
- [Accessibility](#accessibility) (3)
- [Air](#air) (2)
- [Animals](#animals) (5)
- [Buildings and permits](#buildings-and-permits) (2)
- [Cameras](#cameras) (5)
- [City requests](#city-requests) (1)
- [Consumer](#consumer) (1)
- [Events and culture](#events-and-culture) (15)
- [Food](#food) (5)
- [Government and money](#government-and-money) (9)
- [Health and environment](#health-and-environment) (7)
- [Housing](#housing) (4)
- [Maps](#maps) (8)
- [More datasets: Business](#more-datasets-business) (5)
- [More datasets: City Government](#more-datasets-city-government) (33)
- [More datasets: Economic Development](#more-datasets-economic-development) (3)
- [More datasets: Education](#more-datasets-education) (3)
- [More datasets: Energy & Environment](#more-datasets-energy--environment) (1)
- [More datasets: Environment](#more-datasets-environment) (7)
- [More datasets: Government & Finance](#more-datasets-government--finance) (1)
- [More datasets: Health](#more-datasets-health) (4)
- [More datasets: Housing & Development](#more-datasets-housing--development) (9)
- [More datasets: Public Safety](#more-datasets-public-safety) (5)
- [More datasets: Recreation](#more-datasets-recreation) (2)
- [More datasets: Social Services](#more-datasets-social-services) (5)
- [More datasets: Transportation](#more-datasets-transportation) (44)
- [News](#news) (1)
- [Older adults](#older-adults) (1)
- [Parks and nature](#parks-and-nature) (6)
- [People and economy](#people-and-economy) (5)
- [Safety](#safety) (5)
- [Schools](#schools) (3)
- [Streets](#streets) (6)
- [Transit](#transit) (12)
- [Waste](#waste) (1)
- [Water and flood](#water-and-flood) (2)
- [Weather and water](#weather-and-water) (11)
- [Tools and community projects](#tools-and-community-projects)

## AI agent connectors (MCP)

### mcp-nyc-parks

- **Gives:** Parks information
- **Key:** none
- **Documentation:** <https://github.com/pipeworx-io/mcp-nyc-parks>
- **Checked:** ok (2026-11-30)
- **Notes:** Run it yourself; status shows only that the repository page loads.

### mta-mcp

- **Gives:** Transit alerts and equipment outages (no live arrivals)
- **Key:** none
- **Documentation:** <https://github.com/BetaNYC/mta-mcp>
- **Checked:** ok (2026-11-30)
- **Notes:** Run it yourself; status shows only that the repository page loads.

### NY Data Registry MCP

- **Gives:** Lets AI assistants find datasets across New York portals
- **Key:** none
- **Documentation:** <https://github.com/BetaNYC/ny-data-registry-mcp>
- **Checked:** ok (2026-11-30)
- **Notes:** Run it yourself; status shows only that the repository page loads.

### NYC Charter, Laws and Rules

- **Gives:** City law made searchable for AI assistants
- **Key:** none
- **Documentation:** <https://github.com/BetaNYC/nyc-charter-laws-rules>
- **Checked:** ok (2026-11-30)
- **Notes:** Run it yourself; status shows only that the repository page loads.

### NYC Council MCP

- **Gives:** Lets AI assistants search City Council legislation
- **Key:** none
- **Documentation:** <https://github.com/BetaNYC/nyc-council-mcp>
- **Checked:** ok (2026-11-30)
- **Notes:** Run it yourself; status shows only that the repository page loads.

### nyc-311-mcp

- **Gives:** 311 and street parking questions
- **Key:** none
- **Documentation:** <https://github.com/BetaNYC/nyc-311-mcp>
- **Checked:** ok (2026-11-30)
- **Notes:** Run it yourself; status shows only that the repository page loads.

### nyc-checkbook-mcp

- **Gives:** City spending
- **Key:** none
- **Documentation:** <https://github.com/BetaNYC/nyc-checkbook-mcp>
- **Checked:** ok (2026-11-30)
- **Notes:** Run it yourself; status shows only that the repository page loads.

### nyc-property-intel

- **Gives:** Property records across agencies
- **Key:** none
- **Documentation:** <https://github.com/ccedacero/nyc-property-intel>
- **Checked:** ok (2026-11-30)
- **Notes:** Run it yourself; status shows only that the repository page loads.

### nyc-record-mcp

- **Gives:** City Record notices
- **Key:** none
- **Documentation:** <https://github.com/BetaNYC/nyc-record-mcp>
- **Checked:** ok (2026-11-30)
- **Notes:** Run it yourself; status shows only that the repository page loads.

### nyc-subway-mcp-server

- **Gives:** Subway information (small project)
- **Key:** none
- **Documentation:** <https://github.com/hardparking/nyc-subway-mcp-server>
- **Checked:** ok (2026-11-30)
- **Notes:** Run it yourself; status shows only that the repository page loads.

### nys-openlegislation-mcp

- **Gives:** New York State bills
- **Key:** none
- **Documentation:** <https://github.com/BetaNYC/nys-openlegislation-mcp>
- **Checked:** ok (2026-11-30)
- **Notes:** Run it yourself; status shows only that the repository page loads.

### socrata-mcp-server

- **Gives:** Query any Socrata open data portal
- **Key:** none
- **Documentation:** <https://github.com/cyanheads/socrata-mcp-server>
- **Checked:** ok (2026-11-30)
- **Notes:** Run it yourself; status shows only that the repository page loads.

## Accessibility

### Accessible Pedestrian Signal Locations

- **Gives:** Accessible pedestrian signal locations
- **About:** NYC DOT's Accessible Pedestrian Signals (APS) are devices affixed to pedestrian signal poles to assist blind or low vision pedestrians in crossing the street. APS are wired to a pedestrian signal and send audible and vibrotactile indications when pedestrians push a botton installed at a crosswalk.
- **Dataset ID:** de3m-c5p4; last data update in the catalog: 2026-11-19
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/de3m-c5p4>
- **Example request:** <https://data.cityofnewyork.us/resource/de3m-c5p4.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-19.

### Pedestrian Ramp - Program Progress

- **Gives:** Pedestrian ramp program progress
- **About:** New York City Department of Transportation (NYC DOT) has developed a program dedicated to upgrading and installing pedestrian ramps and is committed to making our pedestrian space safe and accessible for all road users. The term corner refers to intersection corners (space on the sidewalk at the int
- **Dataset ID:** e7gc-ub6z; last data update in the catalog: 2026-11-01
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/e7gc-ub6z>
- **Example request:** <https://data.cityofnewyork.us/resource/e7gc-ub6z.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-01.

### Public Restrooms

- **Gives:** Public restrooms
- **About:** This dataset contains information about the public restrooms in New York City. Each row contains as much of the following information as is currently available: the name of the restroom, location information (including geographic coordinates), the location type, operator, any seasonality, hours of o
- **Dataset ID:** i7jb-7jku; last data update in the catalog: 2026-11-04
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/i7jb-7jku>
- **Example request:** <https://data.cityofnewyork.us/resource/i7jb-7jku.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-04.

## Air

### adsb.lol aircraft positions

- **Gives:** Aircraft near a point, live
- **Key:** none
- **Documentation:** <https://api.adsb.lol/docs>
- **Example request:** <https://api.adsb.lol/v2/point/40.71/-74.01/5>
- **Checked:** ok (2026-11-30)
- **Notes:** Community feed under the Open Database License; follow it.

### OpenSky aircraft states

- **Gives:** Aircraft positions in a map area
- **Key:** none
- **Documentation:** <https://openskynetwork.github.io/opensky-api/>
- **Example request:** <https://opensky-network.org/api/states/all?lamin=40.5&lomin=-74.3&lamax=40.9&lomax=-73.7>
- **Checked:** ok (2026-11-30)
- **Notes:** Limited anonymous use; non-commercial terms.

## Animals

### 2018 Central Park Squirrel Census - Squirrel Data

- **Gives:** 2018 Central Park squirrel census
- **About:** The Squirrel Census (https://www.thesquirrelcensus.com/) is a multimedia science, design, and storytelling project focusing on the Eastern gray (Sciurus carolinensis). They count squirrels and present their findings to the public. This table contains squirrel data for each of the 3,023 sightings, in
- **Dataset ID:** vfnx-vebw; last data update in the catalog: 2019-10-18
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/vfnx-vebw>
- **Example request:** <https://data.cityofnewyork.us/resource/vfnx-vebw.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** A fixed 2018 survey. Catalog's last data update: 2019-10-18.

### Dog Runs

- **Gives:** Dog runs
- **About:** Dog runs are large, fenced-in areas for dogs to exercise unleashed during park hours. Each record in this dataset is an individual dog run. Planimetrics have ensured good GIS quality of the data. User guide: https://drive.google.com/open?id=1\_LB-hb9eJ9Bph7K2Yf06\_KOtra8qKppbPnfSyH1lRUg Data Dictionar
- **Dataset ID:** hxx3-bwgv; last data update in the catalog: 2026-11-25
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/hxx3-bwgv>
- **Example request:** <https://data.cityofnewyork.us/resource/hxx3-bwgv.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-25.

### eBird

- **Gives:** Bird sightings
- **Key:** free key
- **Documentation:** <https://documenter.getpostman.com/view/664302/S1ENwy59>
- **Checked:** needs key, not checked
- **Notes:** Terms not reviewed.

### GBIF species records

- **Gives:** Biodiversity records
- **Key:** none
- **Documentation:** <https://techdocs.gbif.org/en/openapi/>
- **Example request:** <https://api.gbif.org/v1/occurrence/search?stateProvince=New%20York&limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Licenses vary by record.

### iNaturalist observations

- **Gives:** Plant and animal sightings near a point
- **Key:** none
- **Documentation:** <https://api.inaturalist.org/v1/docs/>
- **Example request:** <https://api.inaturalist.org/v1/observations?lat=40.7&lng=-74&radius=10&per_page=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Photos carry their own licenses. Follow rate limits.

## Buildings and permits

### DOB NOW: Build – Approved Permits

- **Gives:** Approved building permits
- **About:** List of all approved construction permits in DOB NOW except for \<a href="https://data.cityofnewyork.us/City-Government/DOB-NOW-Electrical-Permit-Applications/dm9a-ab7w"\>Electrical\</a\>, \<a href="https://data.cityofnewyork.us/Housing-Development/DOB-NOW-Build-Elevator-Permit-Applications/kfp4-dz4h"\>El
- **Dataset ID:** rbx6-tga4; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/rbx6-tga4>
- **Example request:** <https://data.cityofnewyork.us/resource/rbx6-tga4.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### DOB Violations

- **Gives:** Building department violations
- **About:** This data set includes older civil penalties (commonly referred to as ‘DOB Violations’) that were issued by the Department of Buildings (DOB) in the Buildings Information System (BIS). For newer civil penalties, see the \<a href="https://data.cityofnewyork.us/d/855j-jady"\>DOB Safety Violations \</a\> d
- **Dataset ID:** 3h2n-5cm9; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/3h2n-5cm9>
- **Example request:** <https://data.cityofnewyork.us/resource/3h2n-5cm9.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

## Cameras

### 511NJ

- **Gives:** New Jersey road events and cameras
- **Key:** free key
- **Documentation:** <https://511nj.org/>
- **Checked:** needs key, not checked
- **Notes:** Terms not reviewed. Access method not checked.

### 511NY cameras

- **Gives:** State road camera listing
- **Key:** free key
- **Documentation:** <https://511ny.org/developers/help>
- **Checked:** needs key, not checked
- **Notes:** Camera images need a developer key and a data-use agreement.

### Mapillary street imagery

- **Gives:** Crowdsourced street-level photos
- **Key:** free key
- **Documentation:** <https://www.mapillary.com/developer/api-documentation>
- **Checked:** needs key, not checked
- **Notes:** Terms not reviewed. Do not try to identify people or plates.

### NYC DOT traffic cameras

- **Gives:** City street camera views (website)
- **Key:** restricted
- **Documentation:** <https://webcams.nyctmc.org/>
- **Checked:** restricted, not checked
- **Notes:** Terms are restrictive. Read them first. Never store frames or track people, faces or plates.

### Windy Webcams API

- **Gives:** Webcams near a point, in a map area or by type, including traffic
- **Key:** free key
- **Documentation:** <https://api.windy.com/webcams/docs>
- **Checked:** needs key, not checked
- **Notes:** Send the key in the x-windy-api-key header. Free tier: smaller images, ads in the player, image links expire in 10 to 15 minutes (its pages disagree). Terms forbid continuous scanning, heavy automated use, publishing graphics of the images, redistribution and identifying people; credit windy.com. Show a view on demand only. Number of New York cameras not checked.

## City requests

### 311 Service Requests from 2020 to Present

- **Gives:** Every 311 service request
- **About:** \<b\>NOTE:\</b\> Learn more about the latest changes to this dataset: https://opendata.cityofnewyork.us/311-service-requests-from-2010-to-present-updates/ 311 responds to thousands of inquiries, comments and requests from customers every single day. This dataset represents only service requests that can
- **Dataset ID:** erm2-nwe9; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/erm2-nwe9>
- **Example request:** <https://data.cityofnewyork.us/resource/erm2-nwe9.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Rows are edited in place; save dated copies. Catalog's last data update: 2026-11-30.

## Consumer

### DCWP Consumer Complaints

- **Gives:** Consumer complaints to the consumer protection department
- **About:** This dataset features consumer complaints submitted to the NYC Department of Consumer and Worker Protection (DCWP).
- **Dataset ID:** nre2-6m2s; last data update in the catalog: 2026-11-02
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/nre2-6m2s>
- **Example request:** <https://data.cityofnewyork.us/resource/nre2-6m2s.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** May name businesses: never publish accusations. Catalog's last data update: 2026-11-02.

## Events and culture

### Film Permits

- **Gives:** Film permits
- **About:** Permits are generally required when asserting the exclusive use of city property, like a sidewalk, a street, or a park. See http://www1.nyc.gov/site/mome/permits/when-permit-required.page
- **Dataset ID:** tg4x-b46p; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/tg4x-b46p>
- **Example request:** <https://data.cityofnewyork.us/resource/tg4x-b46p.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Newest rows have lagged behind the portal update date. Catalog's last data update: 2026-11-30.

### Individual Landmark Sites

- **Gives:** Individual landmark sites
- **About:** This dataset contains site boundaries for all designated individual landmarks as well as administrative information such as site boundary description and designation date.
- **Dataset ID:** buis-pvji; last data update in the catalog: 2026-06-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/buis-pvji>
- **Example request:** <https://data.cityofnewyork.us/resource/buis-pvji.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-06-30.

### Internet Archive search

- **Gives:** Books, audio, film and web items
- **Key:** none
- **Documentation:** <https://archive.org/developers/>
- **Example request:** <https://archive.org/advancedsearch.php?q=title%3A%22new+york%22&fl%5B%5D=identifier&rows=1&output=json>
- **Checked:** ok (2026-11-30)
- **Notes:** Rights vary by item.

### Library of Congress

- **Gives:** Historic photos, maps and newspapers
- **Key:** none
- **Documentation:** <https://www.loc.gov/apis/>
- **Example request:** <https://www.loc.gov/photos/?q=new+york&fo=json&c=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Rights vary by item.

### Met Museum collection

- **Gives:** Artwork records
- **Key:** none
- **Documentation:** <https://metmuseum.github.io/>
- **Example request:** <https://collectionapi.metmuseum.org/public/collection/v1/objects/436535>
- **Checked:** ok (2026-11-30)
- **Notes:** The search endpoint was reported retired; check before relying on it.

### Nager.Date public holidays

- **Gives:** Public holiday dates
- **Key:** none
- **Documentation:** <https://date.nager.at/Api>
- **Example request:** <https://date.nager.at/api/v3/PublicHolidays/2026/US>
- **Checked:** ok (2026-11-30)

### NYC Parks Monuments

- **Gives:** Parks monuments
- **About:** This data consists of permanent public monuments that are maintained by NYC Parks. Prior to being digitized, the original data was stored on index cards dating back to the 1930s. The database is updated periodically to include new monuments, and information is updated for existing monuments. This da
- **Dataset ID:** 6rrm-vxj9; last data update in the catalog: 2026-10-13
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/6rrm-vxj9>
- **Example request:** <https://data.cityofnewyork.us/resource/6rrm-vxj9.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-10-13.

### NYC Permitted Event Information

- **Gives:** Permitted events
- **About:** This list contains information on approved event applications that will occur within the next month. Please note that Permitted Film Events only reflect those permits which will impact one or more streets for at least five days.
- **Dataset ID:** tvpp-9vvx; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/tvpp-9vvx>
- **Example request:** <https://data.cityofnewyork.us/resource/tvpp-9vvx.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### NYPL Digital Collections

- **Gives:** Historic photos and maps
- **Key:** free key
- **Documentation:** <https://api.repo.nypl.org/>
- **Checked:** needs key, not checked

### Public Design Commission Outdoor Public Art Inventory

- **Gives:** Outdoor public art
- **About:** Inventory of City owned public monument, memorials, artworks and markers installed outside on City-owned property.
- **Dataset ID:** 2pg3-gcaa; last data update in the catalog: 2026-09-09
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/2pg3-gcaa>
- **Example request:** <https://data.cityofnewyork.us/resource/2pg3-gcaa.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-09-09.

### SeatGeek

- **Gives:** Event listings
- **Key:** free key
- **Documentation:** <https://platform.seatgeek.com/>
- **Checked:** needs key, not checked
- **Notes:** Terms not reviewed.

### Smithsonian Open Access

- **Gives:** Museum records and images
- **Key:** free key
- **Documentation:** <https://www.si.edu/openaccess/devtools>
- **Checked:** needs key, not checked
- **Notes:** Terms not reviewed. The documentation link could not be confirmed by an automated check.

### Ticketmaster Discovery

- **Gives:** Concerts and events
- **Key:** free key
- **Documentation:** <https://developer.ticketmaster.com/products-and-docs/apis/discovery-api/v2/>
- **Checked:** needs key, not checked
- **Notes:** Strict display terms. Terms not reviewed.

### Wikidata query service

- **Gives:** Structured facts about places and people
- **Key:** none
- **Documentation:** <https://www.wikidata.org/wiki/Wikidata:Data_access>
- **Example request:** <https://query.wikidata.org/sparql?format=json&query=SELECT%20%3Fl%20WHERE%20%7B%20wd%3AQ60%20rdfs%3Alabel%20%3Fl%20%7D%20LIMIT%201>
- **Checked:** ok (2026-11-30)

### Wikipedia page summaries

- **Gives:** Short descriptions of places
- **Key:** none
- **Documentation:** <https://en.wikipedia.org/api/rest_v1/>
- **Example request:** <https://en.wikipedia.org/api/rest_v1/page/summary/Central_Park>
- **Checked:** ok (2026-11-30)
- **Notes:** Credit Wikipedia and follow its license.

## Food

### DOHMH New York City Restaurant Inspection Results

- **Gives:** Restaurant inspection results
- **About:** The dataset contains every sustained or not yet adjudicated violation citation from every full or special program inspection conducted up to three years prior to the most recent inspection for restaurants and college cafeterias in an active status on the RECORD DATE (date of the data pull). When an
- **Dataset ID:** 43nn-pn8j; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/43nn-pn8j>
- **Example request:** <https://data.cityofnewyork.us/resource/43nn-pn8j.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### Food Scrap Drop-Off Locations in NYC

- **Gives:** Food scrap drop-off sites
- **About:** Locations where NYC residents can drop off their food scraps to be composted. For more information, visit https://www.nyc.gov/site/dsny/collection/residents/food-scrap-drop-off.page.
- **Dataset ID:** if26-z6xq; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/if26-z6xq>
- **Example request:** <https://data.cityofnewyork.us/resource/if26-z6xq.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### NYC Farmers Markets

- **Gives:** Farmers markets
- **About:** Annual list of farmers markets across the five boroughs that have varying vendors, products, and EBT acceptance.
- **Dataset ID:** 8vwk-6iz2; last data update in the catalog: 2026-07-15
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/8vwk-6iz2>
- **Example request:** <https://data.cityofnewyork.us/resource/8vwk-6iz2.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-07-15.

### openFDA food recalls

- **Gives:** Food recall reports
- **Key:** none
- **Documentation:** <https://open.fda.gov/apis/food/enforcement/>
- **Example request:** <https://api.fda.gov/food/enforcement.json?search=state:NY&limit=1>
- **Checked:** ok (2026-11-30)

### USDA FoodData Central

- **Gives:** Food and nutrient records
- **Key:** free key
- **Documentation:** <https://fdc.nal.usda.gov/api-guide>
- **Checked:** needs key, not checked
- **Notes:** Terms not reviewed.

## Government and money

### Checkbook NYC

- **Gives:** City spending, contracts and payroll
- **Key:** none
- **Documentation:** <https://www.checkbooknyc.com/data-feeds>
- **Checked:** failed: HTTP 302 (2026-11-30)

### Congress.gov

- **Gives:** Federal bills and members
- **Key:** free key
- **Documentation:** <https://api.congress.gov/>
- **Checked:** needs key, not checked
- **Notes:** Terms not reviewed.

### CourtListener

- **Gives:** Court opinions and dockets
- **Key:** free key
- **Documentation:** <https://www.courtlistener.com/help/api/>
- **Example request:** <https://www.courtlistener.com/api/rest/v4/search/?q=%22New+York+City%22&type=o>
- **Checked:** needs key, not checked
- **Notes:** The anonymous search request was refused on 2026-11-30. May name people: follow the rules.

### Databook NYC

- **Gives:** City datasets arranged by agency and project (website)
- **Key:** none
- **Documentation:** <https://databook.wegov.nyc/>
- **Checked:** ok (2026-11-30)

### Federal Register

- **Gives:** Federal rules and notices
- **Key:** none
- **Documentation:** <https://www.federalregister.gov/developers/documentation/api/v1>
- **Example request:** <https://www.federalregister.gov/api/v1/documents.json?per_page=1&conditions%5Bterm%5D=New+York>
- **Checked:** ok (2026-11-30)

### NY Open Legislation

- **Gives:** State bills and laws
- **Key:** free key
- **Documentation:** <https://legislation.nysenate.gov/static/docs/html/index.html>
- **Checked:** needs key, not checked
- **Notes:** Terms not reviewed.

### NYC API Portal

- **Gives:** City agency APIs behind one sign-up
- **Key:** free key
- **Documentation:** <https://api-portal.nyc.gov/>
- **Checked:** needs key, not checked
- **Notes:** Terms not reviewed.

### NYC Council Legistar

- **Gives:** Council bills, meetings and votes
- **Key:** free key
- **Documentation:** <https://council.nyc.gov/legislation/api/>
- **Checked:** needs key, not checked
- **Notes:** Needs a token. Terms not reviewed.

### USAspending

- **Gives:** Federal spending and awards
- **Key:** none
- **Documentation:** <https://api.usaspending.gov/>
- **Example request:** <https://api.usaspending.gov/api/v2/references/toptier_agencies/>
- **Checked:** ok (2026-11-30)

## Health and environment

### Air Quality and Health Impacts

- **Gives:** Air quality and health impacts
- **About:** Dataset contains information on New York City air quality surveillance data. Air pollution is one of the most important environmental threats to urban populations and while all people are exposed, pollutant emissions, levels of exposure, and population vulnerability vary across neighborhoods. Exposu
- **Dataset ID:** c3uy-2p5r; last data update in the catalog: 2026-06-18
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/c3uy-2p5r>
- **Example request:** <https://data.cityofnewyork.us/resource/c3uy-2p5r.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-06-18.

### ClinicalTrials.gov

- **Gives:** Clinical studies, searchable by location
- **Key:** none
- **Documentation:** <https://clinicaltrials.gov/data-api/api>
- **Example request:** <https://clinicaltrials.gov/api/v2/studies?query.locn=New+York&pageSize=1>
- **Checked:** ok (2026-11-30)

### EPA AirNow

- **Gives:** Current air quality
- **Key:** free key
- **Documentation:** <https://docs.airnowapi.org/>
- **Checked:** needs key, not checked

### Heat Vulnerability Index Rankings

- **Gives:** Heat vulnerability rankings by area
- **About:** The Heat Vulnerability Index (HVI) shows neighborhoods whose residents are more at risk for dying during and immediately following extreme heat. It uses a statistical model to summarize the most important social and environmental factors that contribute to neighborhood heat risk. The factors include
- **Dataset ID:** 4mhf-duep; last data update in the catalog: 2024-09-19
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/4mhf-duep>
- **Example request:** <https://data.cityofnewyork.us/resource/4mhf-duep.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2024-09-19.

### OpenAQ

- **Gives:** Air quality measurements
- **Key:** free key
- **Documentation:** <https://docs.openaq.org/>
- **Checked:** needs key, not checked
- **Notes:** Terms not reviewed.

### openFDA drug shortages

- **Gives:** Current drug shortages
- **Key:** none
- **Documentation:** <https://open.fda.gov/apis/drug/drugshortages/>
- **Example request:** <https://api.fda.gov/drug/shortages.json?limit=1>
- **Checked:** ok (2026-11-30)

### PurpleAir

- **Gives:** Community air sensors
- **Key:** free key
- **Documentation:** <https://api.purpleair.com/>
- **Checked:** needs key, not checked
- **Notes:** Free allowance is limited. Terms not reviewed.

## Housing

### Housing Maintenance Code Complaints and Problems

- **Gives:** Housing complaints and problems
- **About:** The Department of Housing Preservation and Development (HPD) records complaints that are made by the public for conditions which violate the New York City Housing Maintenance Code (HMC) or the New York State Multiple Dwelling Law (MDL).
- **Dataset ID:** ygpa-z7cr; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/ygpa-z7cr>
- **Example request:** <https://data.cityofnewyork.us/resource/ygpa-z7cr.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### Housing Maintenance Code Violations

- **Gives:** Housing code violations by building
- **About:** Pursuant to New York City’s Housing Maintenance Code, the Department of Housing Preservation and Development (HPD) issues violations against conditions, in rental dwelling units and buildings, that have been verified to violate the New York City Housing Maintenance Code (HMC) or the New York State M
- **Dataset ID:** wvxf-dwi5; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/wvxf-dwi5>
- **Example request:** <https://data.cityofnewyork.us/resource/wvxf-dwi5.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Status changes after issue. Catalog's last data update: 2026-11-30.

### HUD User data

- **Gives:** Rent and income limits
- **Key:** free key
- **Documentation:** <https://www.huduser.gov/portal/dataset/fmr-api.html>
- **Checked:** needs key, not checked
- **Notes:** Terms not reviewed. The documentation link could not be confirmed by an automated check.

### Primary Land Use Tax Lot Output (PLUTO)

- **Gives:** Facts about every tax lot (PLUTO)
- **About:** Extensive land use and geographic data at the tax lot level in comma-separated values (CSV) file format. The PLUTO files contain more than seventy fields derived from data maintained by city agencies. All previously released versions of this data are available on the \<a href="https://www.nyc.gov/con
- **Dataset ID:** 64uk-42ks; last data update in the catalog: 2026-11-23
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/64uk-42ks>
- **Example request:** <https://data.cityofnewyork.us/resource/64uk-42ks.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-23.

## Maps

### BUILDING

- **Gives:** Building footprints
- **About:** Footprint outlines of buildings in New York City. Please see the following link for additional documentation: https://github.com/CityOfNewYork/nyc-geo-metadata/blob/master/Metadata/Metadata\_BuildingFootprints.md For additional resources, please refer to: https://nycmaps-nyc.hub.arcgis.com/search?tag
- **Dataset ID:** 5zhs-2jue; last data update in the catalog: 2026-11-23
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/5zhs-2jue>
- **Example request:** <https://data.cityofnewyork.us/resource/5zhs-2jue.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-23.

### FCC area lookup

- **Gives:** Census block and county for coordinates
- **Key:** none
- **Documentation:** <https://geo.fcc.gov/api/census/>
- **Example request:** <https://geo.fcc.gov/api/census/area?lat=40.7&lon=-74&format=json>
- **Checked:** ok (2026-11-30)

### NYC Geoclient

- **Gives:** Official city geocoder
- **Key:** free key
- **Documentation:** <https://api-portal.nyc.gov/>
- **Checked:** needs key, not checked

### NYC GeoSearch

- **Gives:** Address to coordinates and building IDs
- **Key:** none
- **Documentation:** <https://geosearch.planninglabs.nyc/docs/>
- **Example request:** <https://geosearch.planninglabs.nyc/v2/search?text=120%20Broadway&size=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Returns a best guess: confirm the house number matches.

### OpenFreeMap

- **Gives:** Free map tiles and styles for MapLibre
- **Key:** none
- **Documentation:** <https://openfreemap.org/>
- **Example request:** <https://tiles.openfreemap.org/styles/liberty>
- **Checked:** ok (2026-11-30)

### Overpass API (OpenStreetMap)

- **Gives:** Query OpenStreetMap features
- **Key:** none
- **Documentation:** <https://wiki.openstreetmap.org/wiki/Overpass_API>
- **Example request:** <https://overpass-api.de/api/interpreter?data=%5Bout%3Ajson%5D%3Bnode%5Bamenity%3Ddrinking_water%5D%2840.75%2C-73.99%2C40.76%2C-73.98%29%3Bout%205%3B>
- **Checked:** failed: HTTP 502 (2026-11-30)
- **Notes:** Shared volunteer servers: keep requests small and rare.

### US Census Geocoder

- **Gives:** Address to coordinates, including outside the city
- **Key:** none
- **Documentation:** <https://geocoding.geo.census.gov/geocoder/Geocoding_Services_API.html>
- **Example request:** <https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?address=120+Broadway%2C+New+York%2C+NY&benchmark=Public_AR_Current&format=json>
- **Checked:** ok (2026-11-30)

### Zippopotam ZIP lookup

- **Gives:** Place name and coordinates for a ZIP code
- **Key:** none
- **Documentation:** <https://api.zippopotam.us/>
- **Example request:** <https://api.zippopotam.us/us/10001>
- **Checked:** ok (2026-11-30)

## More datasets: Business

### DCWP Licensed Vehicles

- **Gives:** Department of Consumer and Worker Protection (DCWP)
- **About:** DCWP issues license plates and/or decals to sightseeing buses, tow trucks, pedicabs and horse drawn cabs. This data set features all active vehicles licensed by DCWP.
- **Dataset ID:** 9vpn-rpgs; last data update in the catalog: 2026-05-02
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/9vpn-rpgs>
- **Example request:** <https://data.cityofnewyork.us/resource/9vpn-rpgs.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-05-02.

### Issued Licenses

- **Gives:** Department of Consumer and Worker Protection (DCWP)
- **About:** This dataset features licenses issued by the NYC Department of Consumer and Worker Protection (DCWP)—formerly the Department of Consumer Affairs (DCA).
- **Dataset ID:** w7w3-xahh; last data update in the catalog: 2026-11-27
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/w7w3-xahh>
- **Example request:** <https://data.cityofnewyork.us/resource/w7w3-xahh.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-27.

### License Applications

- **Gives:** Department of Consumer and Worker Protection (DCWP)
- **About:** This dataset features all license applications submitted to the NYC Department of Consumer and Worker Protection (DCWP)—formerly the Department of Consumer Affairs (DCA). It includes applications where a license was issued or renewed, denied, withdrawn, or remains in pending status. If applicable, t
- **Dataset ID:** ptev-4hud; last data update in the catalog: 2026-11-27
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/ptev-4hud>
- **Example request:** <https://data.cityofnewyork.us/resource/ptev-4hud.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-27.

### Office of Labor Policy & Standards Enforcement Matters (Historical)

- **Gives:** Department of Consumer and Worker Protection (DCWP)
- **About:** The Department of Consumer and Worker Protection's Office of Labor Policy & Standards (OLPS) protects workers and enforces local labor laws that help ensure a fair workplace for all persons working in the City, and to ensure they can realize their rights. This dataset provides a list of all worker c
- **Dataset ID:** c292-vzrn; last data update in the catalog: 2024-05-16
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/c292-vzrn>
- **Example request:** <https://data.cityofnewyork.us/resource/c292-vzrn.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2024-05-16.

### Office of Labor Policy & Standards Workplace Inquiries (Historical)

- **Gives:** Department of Consumer and Worker Protection (DCWP)
- **About:** The dataset provides the list of inquiries received by DCWP’s Office of Labor Policy & Standards (OLPS). OLPS is NYC’s central resource for workers. OLPS is charged to protect and promote labor standards and policies that create fair workplaces to ensure all workers can realize their rights, regardl
- **Dataset ID:** 2z24-2htf; last data update in the catalog: 2024-05-16
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/2z24-2htf>
- **Example request:** <https://data.cityofnewyork.us/resource/2z24-2htf.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2024-05-16.

## More datasets: City Government

### 311 Resolution Satisfaction Survey

- **Gives:** Office of Technology and Innovation (OTI)
- **About:** Every customer who makes a \<a href="https://data.cityofnewyork.us/d/erm2-nwe9" target="\_blank" rel="noopener"\>Service Request to 311\</a\> and provides their contact information is offered the 311 Resolution Satisfaction Survey to provide feedback on their satisfaction with how a City Agency resolved
- **Dataset ID:** 5ijn-vbdv; last data update in the catalog: 2026-11-09
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/5ijn-vbdv>
- **Example request:** <https://data.cityofnewyork.us/resource/5ijn-vbdv.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-09.

### ACRIS - Real Property Legals

- **Gives:** Department of Finance (DOF)
- **About:** Property Details for Real Property Related Documents Recorded in ACRIS
- **Dataset ID:** 8h5j-fqxa; last data update in the catalog: 2026-11-10
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/8h5j-fqxa>
- **Example request:** <https://data.cityofnewyork.us/resource/8h5j-fqxa.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-10.

### ACRIS - Real Property Master

- **Gives:** Department of Finance (DOF)
- **About:** Document Details for Real Property Related Documents Recorded in ACRIS
- **Dataset ID:** bnx9-e6tj; last data update in the catalog: 2026-11-10
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/bnx9-e6tj>
- **Example request:** <https://data.cityofnewyork.us/resource/bnx9-e6tj.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-10.

### ACRIS - Real Property Parties

- **Gives:** Department of Finance (DOF)
- **About:** Party Names for Real Property Related Documents Recorded in ACRIS
- **Dataset ID:** 636b-3b5g; last data update in the catalog: 2026-11-10
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/636b-3b5g>
- **Example request:** <https://data.cityofnewyork.us/resource/636b-3b5g.json?$limit=1>
- **Checked:** failed: TimeoutError (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-10.

### Centerline

- **Gives:** Office of Technology and Innovation (OTI)
- **About:** The NYC Street Centerline (CSCL) is a road-bed representation of New York City streets containing address ranges and other information such as traffic directions, road types, segment types.
- **Dataset ID:** inkn-q76z; last data update in the catalog: 2026-11-28
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/inkn-q76z>
- **Example request:** <https://data.cityofnewyork.us/resource/inkn-q76z.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-28.

### City Agency Food Procurement (Good Food Purchasing Initiative)

- **Gives:** Mayor's Office of Food Policy (MOFP)
- **About:** This dataset includes an item-by-item list of food items purchased by the City including, whenever possible, item description, weight, quantity, City agency making the purchase, and other variables. The data is collected as part of the City's Good Food Purchasing (GFP) initiative. The Good Food Purc
- **Dataset ID:** usrf-za7k; last data update in the catalog: 2026-10-29
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/usrf-za7k>
- **Example request:** <https://data.cityofnewyork.us/resource/usrf-za7k.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-10-29.

### City Clerk eLobbyist Data

- **Gives:** Office of the City Clerk (OCC)
- **About:** Data set includes the filings for Client Registrations and Periodic Reports filed by Lobbyist.
- **Dataset ID:** fmf3-knd8; last data update in the catalog: 2026-11-04
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/fmf3-knd8>
- **Example request:** <https://data.cityofnewyork.us/resource/fmf3-knd8.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-04.

### Department of Youth and Community Development (DYCD) Contracts

- **Gives:** Department of Youth and Community Development (DYCD)
- **About:** This dataset provides information describing Department of Youth and Community Development (DYCD) contracts including dollar amounts funded and contract registration information. Contract information is displayed per fiscal year, though the total amount funded for a given contract across fiscal year
- **Dataset ID:** graj-69em; last data update in the catalog: 2026-09-23
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/graj-69em>
- **Example request:** <https://data.cityofnewyork.us/resource/graj-69em.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-09-23.

### DSNY - PlowNYC Data

- **Gives:** Department of Sanitation (DSNY)
- **About:** A table containing physical ID (a unique street segment identifier) and the date/time with which it was last associated with a GPS signal emitted by a NYC Department of Sanitation (DSNY) snow clearing vehicle. The PlowNYC website (https://plownyc.cityofnewyork.us/plownyc/) allows you to track the pr
- **Dataset ID:** rmhc-afj9; last data update in the catalog: 2026-02-25
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/rmhc-afj9>
- **Example request:** <https://data.cityofnewyork.us/resource/rmhc-afj9.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-02-25.

### DSNY - Snow Priority Designation

- **Gives:** Department of Sanitation (DSNY)
- **About:** Citywide DSNY snow priority street designation for snow clearing operations
- **Dataset ID:** sh4i-rsb8; last data update in the catalog: 2024-02-06
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/sh4i-rsb8>
- **Example request:** <https://data.cityofnewyork.us/resource/sh4i-rsb8.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2024-02-06.

### DSNY Salt Usage

- **Gives:** Department of Sanitation (DSNY)
- **About:** The amount of salt the NYC Department of Sanitation (DSNY) dispenses from salt sites during snow season. DSNY is responsible for the removal of snow and ice from all New York City highways and streets during and post snowstorms. A common way to clear icy roads is to apply a layer of salt, which lowe
- **Dataset ID:** tavr-zknk; last data update in the catalog: 2026-04-16
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/tavr-zknk>
- **Example request:** <https://data.cityofnewyork.us/resource/tavr-zknk.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-04-16.

### Evictions

- **Gives:** Department of Investigation (DOI)
- **About:** This dataset lists executed evictions within the five boroughs for the years 2017-Present (data prior to January 1, 2017, is not available). The data fields may be sorted by 20 categories of information including Court Index Number, Docket Number, Eviction Address, Marshal First or Last Name, Boroug
- **Dataset ID:** 6z8x-wfk4; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/6z8x-wfk4>
- **Example request:** <https://data.cityofnewyork.us/resource/6z8x-wfk4.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### Facilities Database

- **Gives:** Department of City Planning (DCP)
- **About:** The Department of City Planning aggregates information about 30,000+ facilities and program sites that are owned, operated, funded, licensed, or certified by a City, State, or Federal agency in the City of New York into a central database called the City Planning Facilities Database (FacDB). These f
- **Dataset ID:** ji82-xba5; last data update in the catalog: 2026-07-16
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/ji82-xba5>
- **Example request:** <https://data.cityofnewyork.us/resource/ji82-xba5.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-07-16.

### LinkNYC Kiosk Status

- **Gives:** Office of Technology and Innovation (OTI)
- **About:** This dataset provides the most current listing of LinkNYC Kiosks, their location, and the status of the Link’s wifi, tablet, and phone.
- **Dataset ID:** n6c5-95xh; last data update in the catalog: 2026-12-01
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/n6c5-95xh>
- **Example request:** <https://data.cityofnewyork.us/resource/n6c5-95xh.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-12-01.

### LinkNYC Usage Statistics (Historical Data)

- **Gives:** Office of Technology and Innovation (OTI)
- **About:** LinkNYC is replacing the City’s outdated public telephones with a network of kiosks that provide free high-speed Wi-Fi, nationwide calling, a dedicated 911 button, charging ports for mobile devices, and access to selected websites. This dataset contains data on how the LinkNYC kiosks are being used,
- **Dataset ID:** 69wu-b929; last data update in the catalog: 2020-01-09
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/69wu-b929>
- **Example request:** <https://data.cityofnewyork.us/resource/69wu-b929.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2020-01-09.

### Mayor's Management Report - Agency Performance Indicators

- **Gives:** Mayor's Office of Operations (OPS)
- **About:** This dataset reflects measures of agency performance, organized by goal. Components of this full dataset appear in the Dynamic Mayor's Management Report (DMMR, dmmr.nyc.gov), the Mayor's Management Report (MMR) and Preliminary Mayor's Management Report (PMMR).
- **Dataset ID:** rbed-zzin; last data update in the catalog: 2026-11-16
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/rbed-zzin>
- **Example request:** <https://data.cityofnewyork.us/resource/rbed-zzin.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-16.

### NYC Community Boards

- **Gives:** Mayor's Community Affairs Unit (CAU)
- **About:** \<p.style="padding-bottom:10px"\>Being a New Yorker means playing an active role in shaping your local communities, and one way to do this is to get involved with your local community board. Use this data to find your community board and take part in shaping your neighborhood today! \</p\> This data mak
- **Dataset ID:** ruf7-3wgc; last data update in the catalog: 2025-12-26
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/ruf7-3wgc>
- **Example request:** <https://data.cityofnewyork.us/resource/ruf7-3wgc.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2025-12-26.

### NYC Open Data Release Tracker

- **Gives:** Office of Technology and Innovation (OTI)
- **About:** A list of all datasets that were identified for publication on NYC Open Data and their current release status. For comprehensive information on each dataset currently on NYC Open Data, please refer to \<a href="https://data.cityofnewyork.us/City-Government/Local-Law-251-of-2017-Published-Data-Asset-I
- **Dataset ID:** qj2z-ibhs; last data update in the catalog: 2026-09-23
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/qj2z-ibhs>
- **Example request:** <https://data.cityofnewyork.us/resource/qj2z-ibhs.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-09-23.

### NYC Parks Public Events – Upcoming 14 Days

- **Gives:** Department of Parks and Recreation (DPR)
- **About:** A listing of the next two weeks of events taking place on NYC Parks properties that are open to the public. Data Dictionary available \<a href="https://docs.google.com/spreadsheets/d/1yzTSrRqrWryVJodUEG8\_0TdjEB3SJ4i-/edit?gid=666727337\#gid=666727337"\>here\</a\>.
- **Dataset ID:** w3wp-dpdi; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/w3wp-dpdi>
- **Example request:** <https://data.cityofnewyork.us/resource/w3wp-dpdi.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### NYC Permitted Event Information - Historical

- **Gives:** Office of Citywide Event Coordination and Management (CECM)
- **About:** This list contains information on approved event applications from 2008. Please note that Permitted Film Events only reflect those permits which will impact one or more streets for at least five days. For a current list of events, please refer to NYC Permitted Event Information dataset at https://da
- **Dataset ID:** bkfu-528j; last data update in the catalog: 2026-07-28
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/bkfu-528j>
- **Example request:** <https://data.cityofnewyork.us/resource/bkfu-528j.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-07-28.

### NYC Wi-Fi Hotspot Locations

- **Gives:** Office of Technology and Innovation (OTI)
- **About:** NYC Wi-Fi Hotspot Locations Wi-Fi Providers: CityBridge, LLC (Free Beta): LinkNYC 1 gigabyte (GB), Free Wi-Fi Internet Kiosks Spot On Networks (Free) NYC HOUSING AUTHORITY (NYCHA) Properties Fiberless (Free): Wi-Fi access on Governors Island Free - up to 5 Mbps for users as the part of Governors Isl
- **Dataset ID:** yjub-udmw; last data update in the catalog: 2019-09-26
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/yjub-udmw>
- **Example request:** <https://data.cityofnewyork.us/resource/yjub-udmw.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2019-09-26.

### OATH Hearings Division Case Status

- **Gives:** Office of Administrative Trials and Hearings (OATH)
- **About:** \<b\>NOTE:\</b\> As of May 4, 2026, the Respondent First Name, Respondent Address (Street Name), Respondent Address (City), and Respondent Address (State Name) fields have been removed from this dataset. All other fields and records remain searchable, or as an alternative, use the \<a href="https://a820-
- **Dataset ID:** jz4z-kudi; last data update in the catalog: 2026-11-29
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/jz4z-kudi>
- **Example request:** <https://data.cityofnewyork.us/resource/jz4z-kudi.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-29.

### Open Parking and Camera Violations

- **Gives:** Department of Finance (DOF)
- **About:** The Open Parking and Camera Violations dataset was initially loaded with all violations contained in the mainframe database as of May 2016. Subsequent new violation issuance and updates to existing violations are applied to this data set on the following schedule: \</p\> New or open violations will be
- **Dataset ID:** nc67-uf89; last data update in the catalog: 2026-11-29
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/nc67-uf89>
- **Example request:** <https://data.cityofnewyork.us/resource/nc67-uf89.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-29.

### Parking Violations Issued - Fiscal Year 2026

- **Gives:** Department of Finance (DOF)
- **About:** This dataset provides data on Parking Violations Issued between July 1, 2025 to June 30, 2026. In New York City, the fiscal year begins on July 1st of one calendar year and ends on June 30th of the following calendar year. \<a target="\_blank" href="https://www.nyc.gov/site/omb/faq/frequently-asked-qu
- **Dataset ID:** 9mwx-gamw; last data update in the catalog: 2026-08-18
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/9mwx-gamw>
- **Example request:** <https://data.cityofnewyork.us/resource/9mwx-gamw.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-08-18.

### Preliminary Mayor's Management Report Spending and Budget

- **Gives:** Mayor's Office of Operations (OPS)
- **About:** Contains Spending and Budget information for City agencies, as reported in the Preliminary Mayoral Management Report (PMMR).
- **Dataset ID:** w4ne-9ea9; last data update in the catalog: 2026-03-10
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/w4ne-9ea9>
- **Example request:** <https://data.cityofnewyork.us/resource/w4ne-9ea9.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-03-10.

### Privately Owned Public Spaces (POPS)

- **Gives:** Department of City Planning (DCP)
- **About:** Privately owned public spaces, also known by the acronym POPS, are outdoor and indoor spaces provided for public enjoyment by private owners in exchange for bonus floor area or waivers, an incentive first introduced into New York City's zoning regulations in 1961. To find out more about POPS, visit
- **Dataset ID:** rvih-nhyn; last data update in the catalog: 2026-11-05
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/rvih-nhyn>
- **Example request:** <https://data.cityofnewyork.us/resource/rvih-nhyn.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-05.

### Public Wi-Fi Systems NYC

- **Gives:** Office of Technology and Innovation (OTI)
- **About:** The different providers in New York City of Public Wi-Fi at locations or “Hotspots” distributed across the city, not including service provided on buses or ferries.
- **Dataset ID:** mse5-qs8i; last data update in the catalog: 2019-07-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/mse5-qs8i>
- **Example request:** <https://data.cityofnewyork.us/resource/mse5-qs8i.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2019-07-30.

### Recent Contract Awards

- **Gives:** Department of Citywide Administrative Services (DCAS)
- **About:** The Office of Citywide Procurement (OCP) solicits and awards contracts for a wide variety of goods and services on behalf of all City agencies.
- **Dataset ID:** qyyg-4tf5; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/qyyg-4tf5>
- **Example request:** <https://data.cityofnewyork.us/resource/qyyg-4tf5.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### Register of Community Board Budget Requests

- **Gives:** Mayor's Office of Management & Budget (OMB)
- **About:** This dataset reports each of the projects and programs requested by the City’s 59 community boards. The Register is the charter mandated product of a dynamic and cyclical budget process for the 59 community boards. The community boards consult with agencies on the capital and expense needs of the di
- **Dataset ID:** vn4m-mk4t; last data update in the catalog: 2026-07-08
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/vn4m-mk4t>
- **Example request:** <https://data.cityofnewyork.us/resource/vn4m-mk4t.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-07-08.

### Storefronts Reported Vacant or Not

- **Gives:** Department of Finance (DOF)
- **About:** Storefronts Reported Vacant or Not. The dataset was created to comply with Local Law 157 of 2019. Data is collected using an online portal, which allows owners to provide information about ground and second floor storefronts on their properties. Each row shows a ground floor or second floor storefro
- **Dataset ID:** 92iy-9c3n; last data update in the catalog: 2026-10-13
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/92iy-9c3n>
- **Example request:** <https://data.cityofnewyork.us/resource/92iy-9c3n.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-10-13.

### SweepNYC Street Cleaning

- **Gives:** Department of Sanitation (DSNY)
- **About:** This dataset contains NYC Street Centerline (CSCL) physical\_IDs which represent segments of streets and the date and time those street segments were last visited by a mechanical broom. This dataset is connected to \<a href="https://nyc.gov/sweepnyc"\>SweepNYC (nyc.gov/sweepnyc)\</a\>, a tool maintained
- **Dataset ID:** c23c-uwsm; last data update in the catalog: 2026-11-01
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/c23c-uwsm>
- **Example request:** <https://data.cityofnewyork.us/resource/c23c-uwsm.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-01.

### Zoning Application Portal (ZAP) - BBL

- **Gives:** Department of City Planning (DCP)
- **About:** The Department of City Planning (DCP) processes land use applications submitted by City or other public agencies and other (private) applicants. This data set provides information on land use applications, specifically the project tracking and description data related to approximately 30,000 project
- **Dataset ID:** 2iga-a6mk; last data update in the catalog: 2026-11-05
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/2iga-a6mk>
- **Example request:** <https://data.cityofnewyork.us/resource/2iga-a6mk.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-05.

### Zoning Application Portal (ZAP) - Project Data

- **Gives:** Department of City Planning (DCP)
- **About:** The Department of City Planning (DCP) processes land use applications submitted by City or other public agencies and other (private) applicants. This data set provides information on land use applications, specifically the project tracking and description data related to approximately 30,000 project
- **Dataset ID:** hgx4-8ukb; last data update in the catalog: 2026-11-05
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/hgx4-8ukb>
- **Example request:** <https://data.cityofnewyork.us/resource/hgx4-8ukb.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-05.

## More datasets: Economic Development

### Current Liquor Authority Active Licenses

- **Gives:** Alcoholic Beverage Control, Division of (State Liquor Authority) (state)
- **About:** Liquor Authority current list of all active licenses, includes Temporary Operating Permits and Additional Bar licenses.
- **Dataset ID:** 9s3h-dpkz; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/9s3h-dpkz>
- **Example request:** <https://data.ny.gov/resource/9s3h-dpkz.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### Current SLA Pending Licenses

- **Gives:** Alcoholic Beverage Control, Division of (State Liquor Authority) (state)
- **About:** Liquor Authority Pending Licenses
- **Dataset ID:** f8i8-k2gm; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/f8i8-k2gm>
- **Example request:** <https://data.ny.gov/resource/f8i8-k2gm.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### Retail Food Stores

- **Gives:** Agriculture and Markets, Department of (state)
- **About:** A listing of all retail food stores which are licensed by the Department of Agriculture and Markets.
- **Dataset ID:** 9a8c-vfzj; last data update in the catalog: 2026-10-14
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/9a8c-vfzj>
- **Example request:** <https://data.ny.gov/resource/9a8c-vfzj.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-10-14.

## More datasets: Education

### 2017 DOE High School Directory

- **Gives:** Department of Education (DOE)
- **About:** Directory of Department of Education Schools in 2017.
- **Dataset ID:** s3k6-pzi2; last data update in the catalog: 2017-10-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/s3k6-pzi2>
- **Example request:** <https://data.cityofnewyork.us/resource/s3k6-pzi2.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2017-10-30.

### 2019 - 2020 School Locations

- **Gives:** Department of Education (DOE)
- **About:** 2019 - 2020 School Locations
- **Dataset ID:** wg9x-4ke6; last data update in the catalog: 2019-09-11
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/wg9x-4ke6>
- **Example request:** <https://data.cityofnewyork.us/resource/wg9x-4ke6.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2019-09-11.

### 2019 - 2020 School Point Locations

- **Gives:** Department of Education (DOE)
- **About:** This is an ESRI shape file of school point locations based on the official address. It includes some additional basic and pertinent information needed to link to other data sources. It also includes some basic school information such as Name, Address, Principal, and Principal’s contact information.
- **Dataset ID:** a3nt-yts4; last data update in the catalog: 2019-09-04
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/a3nt-yts4>
- **Example request:** <https://data.cityofnewyork.us/resource/a3nt-yts4.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2019-09-04.

## More datasets: Energy & Environment

### Combined Sewer Overflows (CSOs): Beginning 2013

- **Gives:** Environmental Conservation, Department of (state)
- **About:** The dataset represents the locations of combined sewer overflow (CSOs) outfall locations in NYS. It also includes overflow detection capabilities of CSO communities and overflow frequency data within a specified timeframe.
- **Dataset ID:** ephi-ffu6; last data update in the catalog: 2020-11-11
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/ephi-ffu6>
- **Example request:** <https://data.ny.gov/resource/ephi-ffu6.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2020-11-11.

## More datasets: Environment

### Asset Management Parks System (AMPS) - Work Orders

- **Gives:** Department of Parks and Recreation (DPR)
- **About:** This table is the primary table for information about work orders, and contains general information - including a description of the work, assigned title, request date and completion date - about each work order. Each row represents a single work order. The primary key field is EVT\_CODE. The EVT\_OBJ
- **Dataset ID:** 8sdw-8vja; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/8sdw-8vja>
- **Example request:** <https://data.cityofnewyork.us/resource/8sdw-8vja.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### Forestry Tree Points

- **Gives:** Department of Parks and Recreation (DPR)
- **About:** Record of Forestry tree points for NYC Parks & Recreation. Tree Points and Planting Spaces form the basis of ForMS 2.0’s data inventory and are the core entities that all Service Requests, Inspections, and Work Orders are associated to. The system has built-in rules to ensure that every Tree Point h
- **Dataset ID:** hn5i-inap; last data update in the catalog: 2026-11-26
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/hn5i-inap>
- **Example request:** <https://data.cityofnewyork.us/resource/hn5i-inap.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-26.

### Forestry Work Orders

- **Gives:** Department of Parks and Recreation (DPR)
- **About:** Record of Forestry work orders for NYC Parks & Recreation. Work Orders are used to record activities performed by Parks staff, contractors, other Agencies, or private entities in the case of permitted work. ForMS 2.0 requires that WOs can only be created from an Inspection, with the exception of a D
- **Dataset ID:** bdjm-n7q4; last data update in the catalog: 2026-11-26
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/bdjm-n7q4>
- **Example request:** <https://data.cityofnewyork.us/resource/bdjm-n7q4.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-26.

### Harbor Water Quality

- **Gives:** Department of Environmental Protection (DEP)
- **About:** Harbor water sampling information
- **Dataset ID:** 5uug-f49n; last data update in the catalog: 2026-10-06
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/5uug-f49n>
- **Example request:** <https://data.cityofnewyork.us/resource/5uug-f49n.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-10-06.

### NYC Building Energy and Water Data Disclosure for Local Law 84 2023 to Present (Data for Calendar Year 2022-Present)

- **Gives:** Department of Buildings (DOB)
- **About:** Local Law 84 of 2009 (LL84) requires annual energy and water benchmarking data to be submitted by owners of buildings with more than 50,000 square feet. This data is collected via the Environmental Protection Agency's (EPA) \<a href="https://www.energystar.gov/buildings/tools-and-resources/portfolio-
- **Dataset ID:** 5zyy-y8am; last data update in the catalog: 2026-11-18
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/5zyy-y8am>
- **Example request:** <https://data.cityofnewyork.us/resource/5zyy-y8am.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-18.

### Queens Air Quality Sensor Pilot (February - November 2024)

- **Gives:** Office of Technology and Innovation (OTI)
- **About:** This dataset is from an air quality monitoring pilot in Maspeth, Queens between February and November 2024 as part of the NYC Office of Technology and Innovation's (OTI) Smart City Testbed program (https://testbed.cityofnewyork.us/). The Office of Technology and Innovation (OTI) partnered with the D
- **Dataset ID:** 2juy-aj8e; last data update in the catalog: 2025-10-23
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/2juy-aj8e>
- **Example request:** <https://data.cityofnewyork.us/resource/2juy-aj8e.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2025-10-23.

### Tree Contract Work Details

- **Gives:** Department of Parks and Recreation (DPR)
- **About:** Tree Contract Work Details contains information related to work performed on specific tree work contracts. This dataset can be joined to the Forestry Work Orders dataset (https://data.cityofnewyork.us/Environment/Forestry-Work-Orders/bdjm-n7q4) by joining work\_order\_id from Tree Contract Work Detail
- **Dataset ID:** kcfe-uypz; last data update in the catalog: 2026-11-26
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/kcfe-uypz>
- **Example request:** <https://data.cityofnewyork.us/resource/kcfe-uypz.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-26.

## More datasets: Government & Finance

### Lottery Powerball Winning Numbers: Beginning 2010

- **Gives:** Gaming Commission, New York State (state)
- **About:** Go to http://on.ny.gov/1GpWiHD on the New York Lottery website for past Powerball results and payouts.
- **Dataset ID:** d6yy-54nr; last data update in the catalog: 2026-11-29
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/d6yy-54nr>
- **Example request:** <https://data.ny.gov/resource/d6yy-54nr.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-29.

## More datasets: Health

### Beach Water Samples

- **Gives:** Department of Health and Mental Hygiene (DOHMH)
- **About:** The DOHMH office of Public Health Engineering administers the Beach Surveillance and Monitoring Program for all permitted New York City beaches. The Beach Water Samples data set contains the enterococci measurements of beach water samples collected while administering the Monitoring Program. Monitor
- **Dataset ID:** 2xir-kwzz; last data update in the catalog: 2026-10-05
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/2xir-kwzz>
- **Example request:** <https://data.cityofnewyork.us/resource/2xir-kwzz.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-10-05.

### NYC Dog Licensing Dataset

- **Gives:** Department of Health and Mental Hygiene (DOHMH)
- **About:** Active Dog Licenses. All dog owners residing in NYC are required by law to license their dogs. The data is sourced from the DOHMH Dog Licensing System (https://a816-healthpsi.nyc.gov/DogLicense), where owners can apply for and renew dog licenses. Each record represents a unique dog license that was
- **Dataset ID:** nu7n-tubp; last data update in the catalog: 2026-07-15
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/nu7n-tubp>
- **Example request:** <https://data.cityofnewyork.us/resource/nu7n-tubp.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-07-15.

### Rodent Inspection

- **Gives:** Department of Health and Mental Hygiene (DOHMH)
- **About:** Dataset contains information on rat inspections. Rat Information Portal Data Release Notes April 20, 2015 The Rat Information Portal (RIP) is a web-based mapping application where users can view rat inspection data. Data sources: NYC Department of Health and Mental Hygiene (DOHMH), Division of Envir
- **Dataset ID:** p937-wjvj; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/p937-wjvj>
- **Example request:** <https://data.cityofnewyork.us/resource/p937-wjvj.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### SARS-CoV-2 concentrations measured in NYC Wastewater

- **Gives:** Department of Health and Mental Hygiene (DOHMH)
- **About:** Results of sampling to determine the SARS-CoV-2 N gene levels in NYC DEP Wastewater Resource Recovery Facility (WRRF) influent, disaggregated by the WRRF where the sample was collected, date sample was collected, and date sample was tested. RT-qPCR was changed to digital PCR in April of 2023, result
- **Dataset ID:** f7dc-2q9f; last data update in the catalog: 2026-11-24
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/f7dc-2q9f>
- **Example request:** <https://data.cityofnewyork.us/resource/f7dc-2q9f.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-24.

## More datasets: Housing & Development

### Affordable Housing Production by Building

- **Gives:** Department of Housing Preservation and Development (HPD)
- **About:** The Department of Housing Preservation and Development (HPD) reports on projects, buildings, and units that began after January 1, 2014, and are counted towards either the Housing New York plan (1/1/2014 – 12/31/2021) or the Housing Our Neighbors: A Blueprint for Housing & Homelessness plan (1/1/202
- **Dataset ID:** hg8x-zxpr; last data update in the catalog: 2026-09-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/hg8x-zxpr>
- **Example request:** <https://data.cityofnewyork.us/resource/hg8x-zxpr.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-09-30.

### DOB After Hour Variance Permits

- **Gives:** Department of Buildings (DOB)
- **About:** List of all after-hours variances issued in DOB NOW
- **Dataset ID:** g76y-dcqj; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/g76y-dcqj>
- **Example request:** <https://data.cityofnewyork.us/resource/g76y-dcqj.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### DOB Complaints Received

- **Gives:** Department of Buildings (DOB)
- **About:** This is the universe of complaints received by Department of Buildings (DOB). It includes complaints that come from 311 or that are entered into the system by DOB staff. A Complaint Categories codes can be found at http://www1.nyc.gov/assets/buildings/pdf/bis\_complaint\_disposition\_codes.pdf
- **Dataset ID:** eabe-havv; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/eabe-havv>
- **Example request:** <https://data.cityofnewyork.us/resource/eabe-havv.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### DOB NOW Elevator Safety Compliance

- **Gives:** Department of Buildings (DOB)
- **About:** This data set includes elevator inspection and report filing information through the New York City Department of Buildings' DOB NOW: Elevator Compliance Filings module. The data is collected because the Department of Buildings tracks elevator inspection information.This data include items such as de
- **Dataset ID:** e5aq-a4j2; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/e5aq-a4j2>
- **Example request:** <https://data.cityofnewyork.us/resource/e5aq-a4j2.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### DOB NOW: Build Elevator Device Details

- **Gives:** Department of Buildings (DOB)
- **About:** This collection contains elevator applications, aka job filings, submitted online through the "DOB NOW: BUILD" portal. An approved application allows the applicant to pull a permit and begin work on an elevator project. \</p\> DOB NOW: BUILD is an online portal that allows users to file for permit app
- **Dataset ID:** juyv-2jek; last data update in the catalog: 2026-11-29
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/juyv-2jek>
- **Example request:** <https://data.cityofnewyork.us/resource/juyv-2jek.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-29.

### DOB NOW: Build – Job Application Filings

- **Gives:** Department of Buildings (DOB)
- **About:** List of most job filings filed in DOB NOW. This dataset does not include certain types of job. For Electrical jobs, use https://data.cityofnewyork.us/browse?Data-Collection\_Data-Collection=DOB+NOW+Electrical+Permits+Data. Elevator and LAA jobs will also be published separately.
- **Dataset ID:** w9ak-ipjd; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/w9ak-ipjd>
- **Example request:** <https://data.cityofnewyork.us/resource/w9ak-ipjd.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### DOB NOW: Safety Boiler

- **Gives:** Department of Buildings (DOB)
- **About:** Annual compliance filings for high and low pressure boilers installed in buildings. The Department of Buildings’ Boiler Unit oversees the installation and operation of New York City’s boilers. Property owners are responsible for ensuring that their boilers operate safely and are in compliance with t
- **Dataset ID:** 52dp-yji6; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/52dp-yji6>
- **Example request:** <https://data.cityofnewyork.us/resource/52dp-yji6.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### DOB Permit Issuance

- **Gives:** Department of Buildings (DOB)
- **About:** The Department of Buildings (DOB) issues permits for construction and demolition activities in the City of New York. The construction industry must submit an application to DOB with details of the construction job they would like to complete. The primary types of application, aka job type, are: New
- **Dataset ID:** ipu4-2q9a; last data update in the catalog: 2026-12-01
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/ipu4-2q9a>
- **Example request:** <https://data.cityofnewyork.us/resource/ipu4-2q9a.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-12-01.

### DOB Safety Violations

- **Gives:** Department of Buildings (DOB)
- **About:** This data set includes newer civil penalties (commonly referred to as ‘DOB Violations’) that were issued or payable in DOB NOW. For older civil penalties, see the \<a href="https://data.cityofnewyork.us/d/3h2n-5cm9"\>DOB Violations\</a\> data set (note: some violations are duplicated in both data sets).
- **Dataset ID:** 855j-jady; last data update in the catalog: 2026-11-29
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/855j-jady>
- **Example request:** <https://data.cityofnewyork.us/resource/855j-jady.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-29.

## More datasets: Public Safety

### EMS Incident Dispatch Data

- **Gives:** Fire Department of New York City (FDNY)
- **About:** The EMS Incident Dispatch Data file contains data that is generated by the EMS Computer Aided Dispatch System. The data spans from the time the incident is created in the system to the time the incident is closed in the system. It covers information about the incident as it relates to the assignment
- **Dataset ID:** 76xm-jjuj; last data update in the catalog: 2026-10-07
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/76xm-jjuj>
- **Example request:** <https://data.cityofnewyork.us/resource/76xm-jjuj.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-10-07.

### Fire Incident Dispatch Data

- **Gives:** Fire Department of New York City (FDNY)
- **About:** The Fire Incident Dispatch Data file contains data that is generated by the Starfire Computer Aided Dispatch System. The data spans from the time the incident is created in the system to the time the incident is closed in the system. It covers information about the incident as it relates to the assi
- **Dataset ID:** 8m42-w767; last data update in the catalog: 2026-10-05
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/8m42-w767>
- **Example request:** <https://data.cityofnewyork.us/resource/8m42-w767.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-10-05.

### NYCEM Emergency Notifications

- **Gives:** NYC Emergency Management (NYCEM)
- **About:** Messages sent with information about emergency events and important City services
- **Dataset ID:** 8vv7-7wx3; last data update in the catalog: 2025-09-15
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/8vv7-7wx3>
- **Example request:** <https://data.cityofnewyork.us/resource/8vv7-7wx3.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2025-09-15.

### NYPD Calls for Service (Year to Date)

- **Gives:** Police Department (NYPD)
- **About:** Calls for Service to NYPD's 911 system\</br\> This dataset documents entries into the NYPD 911 system, ICAD. The data is collected from the ICAD system which call takers and dispatchers use to communicate with callers and the NYPD. Each record represents an entry into the system. The data includes ent
- **Dataset ID:** n2zq-pubd; last data update in the catalog: 2026-11-05
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/n2zq-pubd>
- **Example request:** <https://data.cityofnewyork.us/resource/n2zq-pubd.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-05.

### NYPD Complaint Data Current (Year To Date)

- **Gives:** Police Department (NYPD)
- **About:** This dataset includes all valid felony, misdemeanor, and violation crimes reported to the New York City Police Department (NYPD) for all complete quarters so far this year (2019). For additional details, please see the attached data dictionary in the ‘About’ section.
- **Dataset ID:** 5uac-w243; last data update in the catalog: 2026-11-05
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/5uac-w243>
- **Example request:** <https://data.cityofnewyork.us/resource/5uac-w243.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-05.

## More datasets: Recreation

### Capital Project Tracker

- **Gives:** Department of Parks and Recreation (DPR)
- **About:** A listing of all capital projects managed by NYC Parks, and a timeline for their completion. Supporting documentation can be found at the following link (http://www.nycgovparks.org/bigapps/desc/DPR\_CapitalProjectTracker\_001.txt). See JSON and XML feeds here https://data.cityofnewyork.us/Recreation/C
- **Dataset ID:** 4hcv-tc5r; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/4hcv-tc5r>
- **Example request:** <https://data.cityofnewyork.us/resource/4hcv-tc5r.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### Completed Percent for Art projects with artist information

- **Gives:** Department of Cultural Affairs (DCLA)
- **About:** This data set contains the current listing of Department of Cultural Affairs completed Percent for Art projects.
- **Dataset ID:** gzdv-qiga; last data update in the catalog: 2026-06-09
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/gzdv-qiga>
- **Example request:** <https://data.cityofnewyork.us/resource/gzdv-qiga.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-06-09.

## More datasets: Social Services

### Community Food Connection (Quarterly Report)

- **Gives:** Human Resources Administration (HRA)
- **About:** Data contains the number of ‘individuals served’ at food pantries and the number of ‘meals served’ at soup kitchens. Both counts reflect the duplicated persons served by CFC-funded programs.
- **Dataset ID:** mpqk-skis; last data update in the catalog: 2026-11-18
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/mpqk-skis>
- **Example request:** <https://data.cityofnewyork.us/resource/mpqk-skis.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-18.

### Directory of SNAP Centers

- **Gives:** Human Resources Administration (HRA)
- **About:** List of SNAP Centers that offer temporary financial assistance, food stamps and Medicaid to eligible individuals.
- **Dataset ID:** tc6u-8rnp; last data update in the catalog: 2026-07-01
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/tc6u-8rnp>
- **Example request:** <https://data.cityofnewyork.us/resource/tc6u-8rnp.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-07-01.

### LinkNYC Kiosk Locations

- **Gives:** Office of Technology and Innovation (OTI)
- **About:** LinkNYC is the City’s program to provide free high-speed Wi-Fi, nationwide calling, a dedicated 911 button, charging ports for mobile devices, and access to social services. The City has recently begun to roll out a new and improved design of the original LinkNYC kiosk: Link5G. This new design will
- **Dataset ID:** s4kf-3yrf; last data update in the catalog: 2026-04-02
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/s4kf-3yrf>
- **Example request:** <https://data.cityofnewyork.us/resource/s4kf-3yrf.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-04-02.

### NYC Community Based Organizations

- **Gives:** NYC Service
- **About:** Volunteer Opportunities and Finding Organizations.
- **Dataset ID:** i4kb-6ab6; last data update in the catalog: 2019-10-04
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/i4kb-6ab6>
- **Example request:** <https://data.cityofnewyork.us/resource/i4kb-6ab6.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2019-10-04.

### Volunteer Opportunities and Finding Organizations

- **Gives:** NYC Service
- **About:** Volunteer Opportunities and Finding Organizations.
- **Dataset ID:** shpd-5q9m; last data update in the catalog: 2019-10-04
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/shpd-5q9m>
- **Example request:** <https://data.cityofnewyork.us/resource/shpd-5q9m.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2019-10-04.

## More datasets: Transportation

### 511 NY Events: Beginning 2010

- **Gives:** Transportation, Department of (state)
- **About:** The 511NY dataset contain historical traffic and transit event information provided by the New York State Department of Transportation (NYSDOT), the New York City Department of Transportation, the New York State Thruway Authority and the Niagara International Transportation Technology Coalition (Buf
- **Dataset ID:** ah74-pg4w; last data update in the catalog: 2024-07-18
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/ah74-pg4w>
- **Example request:** <https://data.ny.gov/resource/ah74-pg4w.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2024-07-18.

### Automated Traffic Volume Counts

- **Gives:** Department of Transportation (DOT)
- **About:** New York City Department of Transportation (NYC DOT) uses Automated Traffic Recorders (ATR) to collect traffic sample volume counts at bridge crossings and roadways.These counts do not cover the entire year, and the number of days counted per location may vary from year to year.
- **Dataset ID:** 7ym2-wayt; last data update in the catalog: 2026-03-20
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/7ym2-wayt>
- **Example request:** <https://data.cityofnewyork.us/resource/7ym2-wayt.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-03-20.

### Bicycle Counts (Historical)

- **Gives:** Department of Transportation (DOT)
- **About:** As of January 28, 2026, this dataset has been replaced by Bicycle and Pedestrian Counts dataset: https://data.cityofnewyork.us/Transportation/Bicycle-and-Pedestrian-Counts/ct66-47at/about\_data Bicycle counts conducted around New York City at key locations. For the counter locations, please refer to
- **Dataset ID:** uczf-rk3c; last data update in the catalog: 2026-01-28
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/uczf-rk3c>
- **Example request:** <https://data.cityofnewyork.us/resource/uczf-rk3c.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-01-28.

### Bus Breakdown and Delays

- **Gives:** Department of Education (DOE)
- **About:** The Bus Breakdown and Delay system collects information from school bus vendors operating out in the field in real time. Bus staff that encounter delays during the route are instructed to radio the dispatcher at the bus vendor’s central office. The bus vendor staff are then instructed to log into th
- **Dataset ID:** ez4e-fazm; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/ez4e-fazm>
- **Example request:** <https://data.cityofnewyork.us/resource/ez4e-fazm.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### Bus Lanes - Local Streets

- **Gives:** Department of Transportation (DOT)
- **About:** Bus lanes are travel lanes that are restricted to buses during certain hours of the day. All bus lanes have signs posted along the route with specific regulations; lanes marked "Bus Only" and /or painted red. Bus lanes help to keep buses from getting stuck in traffic, generally making travel for bus
- **Dataset ID:** ycrg-ses3; last data update in the catalog: 2026-04-06
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/ycrg-ses3>
- **Example request:** <https://data.cityofnewyork.us/resource/ycrg-ses3.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-04-06.

### Bus Queue Jump Traffic Signal Locations

- **Gives:** Department of Transportation (DOT)
- **About:** A queue jump is a dedicated traffic signal treatment that allows buses to travel sooner than general traffic by providing a separate opportunity to move through an intersection before the main queue. It is often paired with a dedicated bus lane and can be considered a specific form of Transit Signal
- **Dataset ID:** 9tj3-ecrv; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/9tj3-ecrv>
- **Example request:** <https://data.cityofnewyork.us/resource/9tj3-ecrv.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### Dining Out NYC Locations

- **Gives:** Department of Transportation (DOT)
- **About:** New York City Department of Transportation issues licenses to food service establishments to participate in the Dining Out NYC program by allowing sidewalk or roadway dining. For more information please visit the Dining Out NYC website: https://www.diningoutnyc.info/
- **Dataset ID:** fpeh-f7ci; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/fpeh-f7ci>
- **Example request:** <https://data.cityofnewyork.us/resource/fpeh-f7ci.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### DOT In-house Street Resurfacing Projects

- **Gives:** Department of Transportation (DOT)
- **About:** List of all New York City Department of Transportation (NYC DOT) in-house street paving and milling projects for a street block or at an intersection. For information, please the DOT website: https://www.nyc.gov/html/dot/html/motorist/resurfintro.shtml
- **Dataset ID:** ffaf-8mrv; last data update in the catalog: 2026-11-15
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/ffaf-8mrv>
- **Example request:** <https://data.cityofnewyork.us/resource/ffaf-8mrv.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-15.

### EZ Pass Readers 2026

- **Gives:** Department of Transportation (DOT)
- **About:** E-Z Pass readers are installed throughout NYC to determine traffic speed on local streets. The collected data was used to plan traffic calming and reorganizations of NYC streets. Projects like Midtown in Motion (MIM), a congestion management program served midtown Manhattan from 1st to 9th Avenue be
- **Dataset ID:** 6a2s-2t65; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/6a2s-2t65>
- **Example request:** <https://data.cityofnewyork.us/resource/6a2s-2t65.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### For Hire Vehicles (FHV) - Active

- **Gives:** Taxi and Limousine Commission (TLC)
- **About:** PLEASE NOTE: This dataset of all TLC licensed for-hire vehicles in good standing is updated daily between 4–7 PM. Check the “Last Update Date” to confirm it shows today’s or yesterday’s date. If it’s older, find the latest data here: \<a href="https://app.powerbigov.us/view?r=eyJrIjoiNTI0ZmRiNWEtZGNj
- **Dataset ID:** 8wbx-tsch; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/8wbx-tsch>
- **Example request:** <https://data.cityofnewyork.us/resource/8wbx-tsch.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### MTA Bus Automated Camera Enforced Routes: Beginning October 2019

- **Gives:** Metropolitan Transportation Authority (state)
- **About:** This dataset provides information on the implementation dates of Automated Bus Lane Enforcement (ABLE) and Automated Camera Enforcement (ACE) systems across MTA bus routes. ABLE, launched as a pilot in 2019, and later expanded and rebranded as ACE in 2024, uses cameras mounted on buses to capture ve
- **Dataset ID:** ki2b-sg5y; last data update in the catalog: 2026-11-18
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/ki2b-sg5y>
- **Example request:** <https://data.ny.gov/resource/ki2b-sg5y.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-18.

### MTA Bus Automated Camera Enforcement Violations: Beginning October 2019

- **Gives:** Metropolitan Transportation Authority (state)
- **About:** This dataset contains records of violations, including issued violations and those rejected for business reasons. Each row represents an individual violation of a vehicle double parked or blocking a bus lane or bus stop.
- **Dataset ID:** kh8p-hcbm; last data update in the catalog: 2026-11-13
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/kh8p-hcbm>
- **Example request:** <https://data.ny.gov/resource/kh8p-hcbm.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-13.

### MTA Bus Hourly Ridership: Beginning 2025

- **Gives:** Metropolitan Transportation Authority (state)
- **About:** This dataset provides bus ridership estimates on an hourly basis by bus route and class of fare payment.
- **Dataset ID:** gxb3-akrn; last data update in the catalog: 2026-11-24
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/gxb3-akrn>
- **Example request:** <https://data.ny.gov/resource/gxb3-akrn.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-24.

### MTA Bus Route Segment Speeds: Beginning 2025

- **Gives:** Metropolitan Transportation Authority (state)
- **About:** This dataset provides data on how fast buses are traveling between pairs of subsequent timepoints (the major stops on a bus route) for every bus route in the system. It will provide the average speed in miles per hour between pairs of timepoints, the average travel time in minutes, the road distance
- **Dataset ID:** kufs-yh3x; last data update in the catalog: 2026-11-13
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/kufs-yh3x>
- **Example request:** <https://data.ny.gov/resource/kufs-yh3x.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-13.

### MTA Bus Speeds: Beginning 2015

- **Gives:** Metropolitan Transportation Authority (state)
- **About:** Bus Speeds measure how quickly buses travel along their routes.
- **Dataset ID:** cudb-vcni; last data update in the catalog: 2026-11-13
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/cudb-vcni>
- **Example request:** <https://data.ny.gov/resource/cudb-vcni.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-13.

### MTA Central Business District Bus Speeds: Beginning 2023

- **Gives:** Metropolitan Transportation Authority (state)
- **About:** This dataset provides aggregated data on how fast MTA buses are traveling between major stops (timepoints) on a bus route for every route operated by NYCT and MTABC. These segments are categorized as either CBD or Non-CBD. The dataset provides the average speed in miles per hour and the number of bu
- **Dataset ID:** r6db-kkzj; last data update in the catalog: 2026-11-13
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/r6db-kkzj>
- **Example request:** <https://data.ny.gov/resource/r6db-kkzj.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-13.

### MTA LIRR Elevator and Escalator Availability: Beginning 2019

- **Gives:** Metropolitan Transportation Authority (state)
- **About:** The percent of the time that elevators and escalators are operational systemwide.
- **Dataset ID:** 9hjt-526f; last data update in the catalog: 2026-11-13
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/9hjt-526f>
- **Example request:** <https://data.ny.gov/resource/9hjt-526f.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-13.

### MTA Metro-North Elevator and Escalator Availability: Beginning 2021

- **Gives:** Metropolitan Transportation Authority (state)
- **About:** The percent of the time that elevators and escalators are operational systemwide.
- **Dataset ID:** ax67-8386; last data update in the catalog: 2026-11-13
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/ax67-8386>
- **Example request:** <https://data.ny.gov/resource/ax67-8386.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-13.

### MTA NYCT Subway Elevator and Escalator Availability: Beginning 2015

- **Gives:** Metropolitan Transportation Authority (state)
- **About:** The percent of the time that elevators and escalators are operational systemwide.
- **Dataset ID:** rc78-7x78; last data update in the catalog: 2026-11-13
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/rc78-7x78>
- **Example request:** <https://data.ny.gov/resource/rc78-7x78.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-13.

### MTA Service Alerts: 2012 - 2020

- **Gives:** Metropolitan Transportation Authority (state)
- **About:** Historic service alerts archived from the GMS system. This dataset captures all revisions of alerts for incidents affecting the transit network prior to 2020. Unlike the current MTA Service Alerts dataset (https://data.ny.gov/d/7kct-peq7), it does not include an event\_id or update\_number to group up
- **Dataset ID:** 3h5b-5ktz; last data update in the catalog: 2025-02-04
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/3h5b-5ktz>
- **Example request:** <https://data.ny.gov/resource/3h5b-5ktz.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2025-02-04.

### MTA Service Alerts: Beginning April 2020

- **Gives:** Metropolitan Transportation Authority (state)
- **About:** Service alerts in the MTA system are generated to inform passengers of both scheduled and unscheduled events that affect the transit network. These events can range from planned maintenance and construction activities to unexpected incidents such as accidents, track maintenance or planned work and m
- **Dataset ID:** 7kct-peq7; last data update in the catalog: 2026-11-13
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/7kct-peq7>
- **Example request:** <https://data.ny.gov/resource/7kct-peq7.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-13.

### MTA Subway Delay-Causing Incidents: Beginning 2020

- **Gives:** Metropolitan Transportation Authority (state)
- **About:** This dataset presents the number of subway incidents that caused train delays, broken down by line, day type (weekday/weekend), and specific delay category and subcategory.
- **Dataset ID:** g937-7k7c; last data update in the catalog: 2026-11-13
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/g937-7k7c>
- **Example request:** <https://data.ny.gov/resource/g937-7k7c.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-13.

### MTA Subway Elevator and Escalator Asset Inventory

- **Gives:** Metropolitan Transportation Authority (state)
- **About:** Subway Elevator and Escalator Asset Inventory represents active subway elevator and escalator assets in MTA’s subway stations (excluding withdrawn and pending machines).
- **Dataset ID:** 94fv-bak7; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/94fv-bak7>
- **Example request:** <https://data.ny.gov/resource/94fv-bak7.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### MTA Subway Hourly Ridership: 2017-2019

- **Gives:** Metropolitan Transportation Authority (state)
- **About:** This dataset provides subway ridership estimates on an hourly basis by subway station complex and class of fare payment.
- **Dataset ID:** t69i-h2me; last data update in the catalog: 2025-11-06
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/t69i-h2me>
- **Example request:** <https://data.ny.gov/resource/t69i-h2me.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2025-11-06.

### MTA Subway Hourly Ridership: 2020-2024

- **Gives:** Metropolitan Transportation Authority (state)
- **About:** This dataset provides subway ridership estimates on an hourly basis by subway station complex and class of fare payment.
- **Dataset ID:** wujg-7c2s; last data update in the catalog: 2025-10-15
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/wujg-7c2s>
- **Example request:** <https://data.ny.gov/resource/wujg-7c2s.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2025-10-15.

### MTA Subway Major Incidents: Beginning 2015

- **Gives:** Metropolitan Transportation Authority (state)
- **About:** Major Incidents are incidents that delay 50 or more trains, which cause the most disruption to customers.
- **Dataset ID:** ereg-mcvp; last data update in the catalog: 2026-11-13
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/ereg-mcvp>
- **Example request:** <https://data.ny.gov/resource/ereg-mcvp.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-13.

### Raised Crosswalk Locations

- **Gives:** Department of Transportation (DOT)
- **About:** A list of raised crosswalk locations throughout New York City.
- **Dataset ID:** uh2s-ftgh; last data update in the catalog: 2026-11-04
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/uh2s-ftgh>
- **Example request:** <https://data.cityofnewyork.us/resource/uh2s-ftgh.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-04.

### Street and Highway Capital Reconstruction Projects - Block

- **Gives:** Department of Transportation (DOT)
- **About:** This data is a spatial representation of street construction projects. Street and Highway capital projects are major street reconstruction projects, ranging from general street resurfacing projects to full reconstruction of the roadbed, sidewalks, sewer and water pipes and other utilities. Capital p
- **Dataset ID:** jvk9-k4re; last data update in the catalog: 2026-11-01
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/jvk9-k4re>
- **Example request:** <https://data.cityofnewyork.us/resource/jvk9-k4re.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-01.

### Street and Highway Capital Reconstruction Projects - Intersection

- **Gives:** Department of Transportation (DOT)
- **About:** This data is a spatial representation of street construction projects. Street and Highway capital projects are major street reconstruction projects, ranging from general street resurfacing projects to full reconstruction of the roadbed, sidewalks, sewer and water pipes and other utilities. Capital p
- **Dataset ID:** 97nd-ff3i; last data update in the catalog: 2026-11-01
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/97nd-ff3i>
- **Example request:** <https://data.cityofnewyork.us/resource/97nd-ff3i.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-01.

### Street Closures due to Construction Activities by Block and Intersection

- **Gives:** Department of Transportation (DOT)
- **About:** New York City street closure locations stipulated in the NYC DOT Street Construction Permits. This is subject to a full closure, restricting through traffic, for the purpose of conducting construction related activity on a City street. Details about DOT construction permits can be found at Street Wo
- **Dataset ID:** ezy6-djsf; last data update in the catalog: 2026-11-16
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/ezy6-djsf>
- **Example request:** <https://data.cityofnewyork.us/resource/ezy6-djsf.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-16.

### Street Closures due to Construction Activities by Intersection

- **Gives:** Department of Transportation (DOT)
- **About:** DOT Street Closure data identifies locations in the New York City Street Closure map where a street is subject to a full closure, restricting through traffic, for the purpose of conducting construction related activity on a City street. Details about DOT construction permits can be found at Street W
- **Dataset ID:** 478a-yykk; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/478a-yykk>
- **Example request:** <https://data.cityofnewyork.us/resource/478a-yykk.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### Street Construction Permits - Cranes

- **Gives:** Department of Transportation (DOT)
- **About:** DOT issues over 150 different types of sidewalk and roadway construction permits to utilities, contractors, government agencies and homeowners. Permits cover activities such as street openings, sidewalk construction and installing canopies over sidewalks. If cranes are associated with a permit, they
- **Dataset ID:** hcv3-zacv; last data update in the catalog: 2026-11-29
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/hcv3-zacv>
- **Example request:** <https://data.cityofnewyork.us/resource/hcv3-zacv.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-29.

### Street Construction Permits - Stipulations (2020 - Present)

- **Gives:** Department of Transportation (DOT)
- **About:** DOT issues over 150 different types of sidewalk and roadway construction permits to utilities, contractors, government agencies and homeowners. Permits cover activities such as street openings, sidewalk construction and installing canopies over sidewalks. Stipulations are rules that apply to a permi
- **Dataset ID:** gsgx-6efw; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/gsgx-6efw>
- **Example request:** <https://data.cityofnewyork.us/resource/gsgx-6efw.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### Temporary Art Program

- **Gives:** Department of Transportation (DOT)
- **About:** NYC DOT Art collaborates with community-based organizations to commission artists to design and install temporary art on NYC DOT property.
- **Dataset ID:** 3r2x-bnmj; last data update in the catalog: 2026-11-25
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/3r2x-bnmj>
- **Example request:** <https://data.cityofnewyork.us/resource/3r2x-bnmj.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-25.

### Thruway Toll Gantries

- **Gives:** Thruway Authority (state)
- **About:** This dataset shows the locations where toll gantries cross over the Thruway Authority's roadways. The gantries are used to determine tolls for vehicles that pass under them. They contain cameras, E-ZPass tag readers, and license plate readers, all used to bill users via Cashless Tolling.
- **Dataset ID:** pfuu-4nqq; last data update in the catalog: 2021-04-15
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/pfuu-4nqq>
- **Example request:** <https://data.ny.gov/resource/pfuu-4nqq.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2021-04-15.

### Traffic Signal and All-Way Stop Study Requests

- **Gives:** Department of Transportation (DOT)
- **About:** Tracking system for the Traffic Operations Division to service studies related to the traffic signals and their maintenance.
- **Dataset ID:** w76s-c5u4; last data update in the catalog: 2026-11-01
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/w76s-c5u4>
- **Example request:** <https://data.cityofnewyork.us/resource/w76s-c5u4.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-01.

### Traffic Volume Counts (Historical)

- **Gives:** Department of Transportation (DOT)
- **About:** This is static historical dataset. New York City Department of Transportation (NYC DOT) uses Automated Traffic Recorders (ATR) to collect traffic sample volume counts at bridge crossings and roadways. These counts do not cover the entire year, and the number of days counted per location may vary fro
- **Dataset ID:** btm5-ppia; last data update in the catalog: 2022-05-26
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/btm5-ppia>
- **Example request:** <https://data.cityofnewyork.us/resource/btm5-ppia.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2022-05-26.

### Transit Signal Priority (TSP) Corridors

- **Gives:** Department of Transportation (DOT)
- **About:** This dataset identifies bus corridors that have a Transit Signal Priority (TSP) treatment which allow buses to move through intersections more efficiently by providing an earlier green light. Transit Signal Priority (TSP) corridors identify bus route segments that have a Transit Signal Priority (TSP
- **Dataset ID:** iufa-jszv; last data update in the catalog: 2026-11-19
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/iufa-jszv>
- **Example request:** <https://data.cityofnewyork.us/resource/iufa-jszv.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-19.

### Transit Signal Priority (TSP) Locations

- **Gives:** Department of Transportation (DOT)
- **About:** Transit Signal Priority (TSP) is a traffic signal system that allows buses to move through roadway intersections faster by giving them an earlier green light. This dataset shows intersections across New York City where TSP treatments have been deployed and is in operation. It includes information on
- **Dataset ID:** ps5m-zmfg; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/ps5m-zmfg>
- **Example request:** <https://data.cityofnewyork.us/resource/ps5m-zmfg.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### Vehicle Classification Counts (2011 - 2025)

- **Gives:** Department of Transportation (DOT)
- **About:** Vehicle classification counts collected by DOT for New York Metropolitan Transportation Council (NYMTC) to validate the New York Best Practice Model (NYBPM). For NYBPM screenline locations where data has been collected within the last three years are not considered for data collection for the presen
- **Dataset ID:** 96ay-ea4r; last data update in the catalog: 2026-04-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/96ay-ea4r>
- **Example request:** <https://data.cityofnewyork.us/resource/96ay-ea4r.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-04-30.

### VZV Speed Humps

- **Gives:** Department of Transportation (DOT)
- **About:** Speed Humps are a raised area of a roadway designed to reduce vehicle speeds. Dates reflect the first time a speed hump was installed at a location, subsequent removals and/or re-installations are not included.
- **Dataset ID:** jknp-skuy; last data update in the catalog: 2026-11-01
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/jknp-skuy>
- **Example request:** <https://data.cityofnewyork.us/resource/jknp-skuy.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-01.

### VZV Speed Limits

- **Gives:** Department of Transportation (DOT)
- **About:** On November 7, 2014, New York City’s default speed limit was changed from 30 mph to 25 mph. Unless otherwise signed, all streets in New York City are governed by this 25 mph speed limit. Driving at or below 25 MPH decreases stopping distance, gives drivers and pedestrians more time to see each other
- **Dataset ID:** 5mad-ntua; last data update in the catalog: 2026-11-01
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/5mad-ntua>
- **Example request:** <https://data.cityofnewyork.us/resource/5mad-ntua.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-01.

### VZV Street Improvement Projects (SIP) Corridor

- **Gives:** Department of Transportation (DOT)
- **About:** Safety-oriented engineering improvements that use multiple treatments (signals, markings, concrete etc) on both corridors and intersections. Improvements are generally aimed at better organizing traffic, improving travel times, creating shorter, safer pedestrian crossings, and safe routes for bicycl
- **Dataset ID:** if4c-w48d; last data update in the catalog: 2026-11-01
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/if4c-w48d>
- **Example request:** <https://data.cityofnewyork.us/resource/if4c-w48d.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-01.

### VZV Street Improvement Projects (SIP) Intersections

- **Gives:** Department of Transportation (DOT)
- **About:** Safety-oriented engineering improvements that use multiple treatments (signals, markings, concrete etc) on both corridors and intersections. Improvements are generally aimed at better organizing traffic, improving travel times, creating shorter, safer pedestrian crossings, and safe routes for bicycl
- **Dataset ID:** shr7-eqdc; last data update in the catalog: 2026-11-01
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/shr7-eqdc>
- **Example request:** <https://data.cityofnewyork.us/resource/shr7-eqdc.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-01.

## News

### GDELT news search

- **Gives:** Worldwide news mentions, searchable by place name
- **Key:** none
- **Documentation:** <https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/>
- **Example request:** <https://api.gdeltproject.org/api/v2/doc/doc?query=%22New%20York%22&mode=artlist&maxrecords=1&format=json>
- **Checked:** ok (2026-11-30)
- **Notes:** Strict rate limit.

## Older adults

### Older Adult Center (OAC) Activities

- **Gives:** Older adult center activities
- **About:** This dataset contains a listing of events and activities offered by NYC Aging funded Older Adult Centers. There are more than 300 older adult centers (OACs) and affiliated sites throughout the five boroughs that provide healthy meals, fun activities, classes, fitness programs and social services. Fo
- **Dataset ID:** fzy4-e84j; last data update in the catalog: 2026-11-02
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/fzy4-e84j>
- **Example request:** <https://data.cityofnewyork.us/resource/fzy4-e84j.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-02.

## Parks and nature

### 2015 Street Tree Census - Tree Data

- **Gives:** 2015 street tree census
- **About:** Street tree data from the TreesCount! 2015 Street Tree Census, conducted by volunteers and staff organized by NYC Parks & Recreation and partner organizations. Tree data collected includes tree species, diameter and perception of health. Accompanying blockface data is available indicating status of
- **Dataset ID:** uvpi-gqnh; last data update in the catalog: 2017-10-04
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/uvpi-gqnh>
- **Example request:** <https://data.cityofnewyork.us/resource/uvpi-gqnh.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** A fixed 2015 survey. Catalog's last data update: 2017-10-04.

### GreenThumb Garden Info

- **Gives:** Community garden information (GreenThumb)
- **About:** GreenThumb provides programming and material support to over 550 community gardens in New York City. The data contains garden information and is part of the GreenThumb Gardens Data Collection. Data Dictionary: https://docs.google.com/spreadsheets/d/1ItvGzNG8O\_Yj97Tf6am4T-QyhnxP-BeIRjm7ZaUeAxs/edit\#g
- **Dataset ID:** p78i-pat6; last data update in the catalog: 2026-11-25
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/p78i-pat6>
- **Example request:** <https://data.cityofnewyork.us/resource/p78i-pat6.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-25.

### Living Lots NYC

- **Gives:** Vacant lots and how neighbors can use them (website)
- **Key:** none
- **Documentation:** <https://livinglotsnyc.org/>
- **Checked:** ok (2026-11-30)

### National Park Service

- **Gives:** Park information and events
- **Key:** free key
- **Documentation:** <https://www.nps.gov/subjects/developer/api-documentation.htm>
- **Checked:** needs key, not checked
- **Notes:** Terms not reviewed.

### NYC Parks Drinking Fountains

- **Gives:** Parks drinking fountains
- **About:** Each record is either an individual drinking fountain or multiple drinking fountains that are attached to each other. NYC Parks created the dataset using collector for arcgis. All outdoor drinking fountains in parks were collected and a rigorous QA/QC process followed. In addition to the GPS coordin
- **Dataset ID:** qnv7-p7a2; last data update in the catalog: 2024-07-15
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/qnv7-p7a2>
- **Example request:** <https://data.cityofnewyork.us/resource/qnv7-p7a2.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2024-07-15.

### Seating Locations

- **Gives:** Public seating locations
- **About:** This dataset identifies the locations of DOT seating features throughout New York City including benches and leaning bars on sidewalks and at bus stops.
- **Dataset ID:** esmy-s8q5; last data update in the catalog: 2026-11-04
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/esmy-s8q5>
- **Example request:** <https://data.cityofnewyork.us/resource/esmy-s8q5.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-04.

## People and economy

### Bureau of Labor Statistics

- **Gives:** Local jobs and price series
- **Key:** none
- **Documentation:** <https://www.bls.gov/developers/>
- **Example request:** <https://api.bls.gov/publicAPI/v1/timeseries/data/LAUCN360610000000003>
- **Checked:** ok (2026-11-30)

### Census data (ACS)

- **Gives:** Population and neighborhood statistics
- **Key:** none
- **Documentation:** <https://www.census.gov/data/developers/data-sets.html>
- **Example request:** <https://api.census.gov/data/2023/acs/acs5?get=NAME,B01003_001E&for=county:061&in=state:36>
- **Checked:** ok (2026-11-30)

### DATA2GO.NYC

- **Gives:** Neighborhood indicators (website)
- **Key:** none
- **Documentation:** <https://data2go.nyc/>
- **Checked:** ok (2026-11-30)
- **Notes:** Mostly annual figures.

### FRED

- **Gives:** Economic time series
- **Key:** free key
- **Documentation:** <https://fred.stlouisfed.org/docs/api/fred/>
- **Checked:** needs key, not checked
- **Notes:** Terms not reviewed. The documentation link could not be confirmed by an automated check.

### ProPublica Nonprofit Explorer

- **Gives:** Nonprofit tax filings
- **Key:** none
- **Documentation:** <https://projects.propublica.org/nonprofits/api>
- **Example request:** <https://projects.propublica.org/nonprofits/api/v2/search.json?q=food+bank&state%5Bid%5D=NY>
- **Checked:** ok (2026-11-30)
- **Notes:** Follow ProPublica's data terms.

## Safety

### Motor Vehicle Collisions - Crashes

- **Gives:** Motor vehicle crashes
- **About:** The Motor Vehicle Collisions crash table contains details on the crash event. Each row represents a crash event. The Motor Vehicle Collisions data tables contain information from all police reported motor vehicle collisions in NYC. \<a href="https://data.cityofnewyork.us/browse?sortBy=relevance&pageS
- **Dataset ID:** h9gi-nx95; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/h9gi-nx95>
- **Example request:** <https://data.cityofnewyork.us/resource/h9gi-nx95.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### NASA FIRMS

- **Gives:** Satellite fire detections
- **Key:** free key
- **Documentation:** <https://firms.modaps.eosdis.nasa.gov/api/>
- **Checked:** needs key, not checked
- **Notes:** Terms not reviewed.

### Notify NYC alerts (RSS)

- **Gives:** City emergency notices as a feed
- **Key:** none
- **Documentation:** <https://a858-nycnotify.nyc.gov/notifynyc/>
- **Example request:** <https://feeds.everbridge.net/feeds/453003085617722/rss/rss.xml>
- **Checked:** ok (2026-11-30)
- **Notes:** The feed can be empty when there are no active notices. Terms not reviewed.

### OpenFEMA

- **Gives:** Disaster declarations
- **Key:** none
- **Documentation:** <https://www.fema.gov/about/openfema/api>
- **Example request:** <https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries?$top=1&$filter=state%20eq%20%27NY%27>
- **Checked:** ok (2026-11-30)

### USGS earthquakes

- **Gives:** Earthquakes near a point
- **Key:** none
- **Documentation:** <https://earthquake.usgs.gov/fdsnws/event/1/>
- **Example request:** <https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson&latitude=40.7&longitude=-74&maxradiuskm=300&limit=1>
- **Checked:** ok (2026-11-30)

## Schools

### Open Library

- **Gives:** Book records
- **Key:** none
- **Documentation:** <https://openlibrary.org/developers/api>
- **Example request:** <https://openlibrary.org/search.json?q=new+york&limit=1>
- **Checked:** ok (2026-11-30)

### Queens Library Branches

- **Gives:** Queens library branches
- **About:** Hours and locations of Queens Library Branches
- **Dataset ID:** kh3d-xhq7; last data update in the catalog: 2026-07-08
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/kh3d-xhq7>
- **Example request:** <https://data.cityofnewyork.us/resource/kh3d-xhq7.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-07-08.

### School Quality Reports Data

- **Gives:** School quality report data
- **About:** This report shares information about school performance, sets expectations for schools, and promotes school improvement. School Quality Reports: Educator Guides can be found here: https://infohub.nyced.org/reports/students-and-schools/school-quality/school-quality-reports-and-resources/educator-guid
- **Dataset ID:** dnpx-dfnc; last data update in the catalog: 2026-04-09
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/dnpx-dfnc>
- **Example request:** <https://data.cityofnewyork.us/resource/dnpx-dfnc.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-04-09.

## Streets

### DOT Traffic Speeds

- **Gives:** Traffic speeds
- **Dataset ID:** i4gi-tjb9; last data update in the catalog: 2026-12-01
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/i4gi-tjb9>
- **Example request:** <https://data.cityofnewyork.us/resource/i4gi-tjb9.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Has lagged or paused at times; check the newest row. Catalog's last data update: 2026-12-01.

### Parking Regulation Locations and Signs

- **Gives:** Parking regulation signs and locations
- **About:** Department of Transpiration manages approximately 1,000,000 signs on the streets of New York. This dataset contains current and historical parking regulation signs. For all street signs, please use \<a href="https://data.cityofnewyork.us/Transportation/Street-Sign-Work-Orders/qt6m-xctn"\>Street Sign W
- **Dataset ID:** nfid-uabd; last data update in the catalog: 2026-11-25
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/nfid-uabd>
- **Example request:** <https://data.cityofnewyork.us/resource/nfid-uabd.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** City says signs may not reflect temporary changes. Catalog's last data update: 2026-11-25.

### Parking Violations Issued - Fiscal Year 2027

- **Gives:** Parking violations, fiscal 2027
- **About:** This dataset provides data on Parking Violations Issued between July 1, 2026 to June 30, 2027. In New York City, the fiscal year begins on July 1st of one calendar year and ends on June 30th of the following calendar year. \<a target="\_blank" href="https://www.nyc.gov/site/omb/faq/frequently-asked-qu
- **Dataset ID:** pvqr-7yc4; last data update in the catalog: 2026-11-16
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/pvqr-7yc4>
- **Example request:** <https://data.cityofnewyork.us/resource/pvqr-7yc4.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Holds plate fields: drop them on download. Catalog's last data update: 2026-11-16.

### Street Closures due to Construction Activities by Block

- **Gives:** Construction street closures by block
- **About:** DOT Street Closure data identifies locations in the New York City Street Closure map where a street is subject to a full closure, restricting through traffic, for the purpose of conducting construction related activity on a City street. Details about DOT construction permits can be found at Street W
- **Dataset ID:** i6b5-j7bu; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/i6b5-j7bu>
- **Example request:** <https://data.cityofnewyork.us/resource/i6b5-j7bu.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### Street Construction Permits (2022 - Present)

- **Gives:** Street construction permits
- **About:** DOT issues over 150 different types of sidewalk and roadway construction permits to utilities, contractors, government agencies and homeowners. Permits cover activities such as street openings, sidewalk construction and installing canopies over sidewalks. The core permit data, including permittee, t
- **Dataset ID:** tqtj-sjs8; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/tqtj-sjs8>
- **Example request:** <https://data.cityofnewyork.us/resource/tqtj-sjs8.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

### Street Resurfacing Schedule

- **Gives:** Street resurfacing schedule
- **About:** DOT issues a list of streets where crews will be doing milling or resurfacing work each week.\* \*Schedules are subject to change due to inclement weather or equipment issues. For more information, visit NYC DOT website: https://www.nyc.gov/html/dot/html/motorist/resurfintro.shtml
- **Dataset ID:** xnfm-u3k5; last data update in the catalog: 2026-11-30
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/xnfm-u3k5>
- **Example request:** <https://data.cityofnewyork.us/resource/xnfm-u3k5.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-30.

## Transit

### 511NY

- **Gives:** State road events and traffic
- **Key:** free key
- **Documentation:** <https://511ny.org/developers/help>
- **Checked:** needs key, not checked

### Citi Bike (GBFS)

- **Gives:** Live bike and dock counts by station
- **Key:** none
- **Documentation:** <https://gbfs.citibikenyc.com/gbfs/gbfs.json>
- **Checked:** ok (2026-11-30)

### CityBikes

- **Gives:** Bike share systems through one API
- **Key:** none
- **Documentation:** <https://api.citybik.es/v2/>
- **Example request:** <https://api.citybik.es/v2/networks/citi-bike-nyc>
- **Checked:** ok (2026-11-30)

### MTA all service alerts

- **Gives:** Alerts across subway, bus and rail (GTFS-realtime)
- **Key:** none
- **Documentation:** <https://api.mta.info/>
- **Example request:** <https://api-endpoint.mta.info/Dataservice/mtagtfsfeeds/camsys%2Fall-alerts>
- **Checked:** ok (2026-11-30)

### MTA Bus Time

- **Gives:** Live bus positions
- **Key:** free key
- **Documentation:** <https://bustime.mta.info/wiki/Developers/Index>
- **Checked:** needs key, not checked

### MTA elevator and escalator outages

- **Gives:** Current equipment outages
- **Key:** none
- **Documentation:** <https://api.mta.info/>
- **Example request:** <https://api-endpoint.mta.info/Dataservice/mtagtfsfeeds/nyct%2Fnyct_ene.json>
- **Checked:** ok (2026-11-30)

### MTA subway alerts

- **Gives:** Current and planned service alerts (JSON)
- **Key:** none
- **Documentation:** <https://api.mta.info/>
- **Example request:** <https://api-endpoint.mta.info/Dataservice/mtagtfsfeeds/camsys%2Fsubway-alerts.json>
- **Checked:** ok (2026-11-30)
- **Notes:** Live feed; history is not kept for you.

### MTA Subway Hourly Ridership: Beginning 2025

- **Gives:** Subway ridership by station and hour (New York State portal)
- **About:** This dataset provides subway ridership estimates on an hourly basis by subway station complex and class of fare payment.
- **Dataset ID:** 5wq4-mkjj; last data update in the catalog: 2026-11-25
- **Key:** none
- **Documentation:** <https://data.ny.gov/d/5wq4-mkjj>
- **Example request:** <https://data.ny.gov/resource/5wq4-mkjj.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-25.

### MTA subway realtime (A C E)

- **Gives:** Live train positions and arrivals (GTFS-realtime, binary)
- **Key:** none
- **Documentation:** <https://api.mta.info/>
- **Example request:** <https://api-endpoint.mta.info/Dataservice/mtagtfsfeeds/nyct%2Fgtfs-ace>
- **Checked:** ok (2026-11-30)

### MTA subway schedule (GTFS)

- **Gives:** Stations, lines and timetables (zip download)
- **Key:** none
- **Documentation:** <https://www.mta.info/developers>
- **Example request:** <https://rrgtfsfeeds.s3.amazonaws.com/gtfs_subway.zip>
- **Checked:** ok (2026-11-30)

### NYC Ferry developer feeds

- **Gives:** Ferry schedules and live updates
- **Key:** none
- **Documentation:** <https://www.ferry.nyc/developer-tools/>
- **Checked:** ok (2026-11-30)
- **Notes:** Status shows only that the developer page loads; feed addresses are listed there.

### Transitland

- **Gives:** Many transit systems in one API
- **Key:** free key
- **Documentation:** <https://www.transit.land/documentation>
- **Checked:** needs key, not checked
- **Notes:** The documentation link could not be confirmed by an automated check.

## Waste

### DSNY Frequencies

- **Gives:** Sanitation collection frequencies by area
- **About:** Citywide DSNY frequency boundaries for collection operation (refuse, recycling, organics, bulk items). These boundaries are sub-divisions of DSNY sections.
- **Dataset ID:** rv63-53db; last data update in the catalog: 2026-09-22
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/rv63-53db>
- **Example request:** <https://data.cityofnewyork.us/resource/rv63-53db.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-09-22.

## Water and flood

### FloodNet: Sensor Deployment Metadata

- **Gives:** FloodNet street flood sensor locations
- **About:** For the FloodNet data collection page, please follow \<a href="https://data.cityofnewyork.us/browse?Data-Collection\_Data-Collection=FloodNet+NYC"\>this link\</a\>. This data consists of metadata for each FloodNet sensor including its location. This data can be used to associate FloodNet sensor metadata
- **Dataset ID:** kb2e-tjy3; last data update in the catalog: 2026-11-15
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/kb2e-tjy3>
- **Example request:** <https://data.cityofnewyork.us/resource/kb2e-tjy3.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-15.

### FloodNet: Street Flooding Events Measured by FloodNet Sensors

- **Gives:** Street flooding events measured by FloodNet sensors
- **About:** For the FloodNet data collection page, please follow \<a href="https://data.cityofnewyork.us/browse?Data-Collection\_Data-Collection=FloodNet+NYC"\>this link\</a\>. Data presented here were collected by the FloodNet project, which is a collaboration between researchers at academic institutions (New York
- **Dataset ID:** aq7i-eu5q; last data update in the catalog: 2026-11-15
- **Key:** none
- **Documentation:** <https://data.cityofnewyork.us/d/aq7i-eu5q>
- **Example request:** <https://data.cityofnewyork.us/resource/aq7i-eu5q.json?$limit=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Catalog's last data update: 2026-11-15.

## Weather and water

### Airport weather (METAR)

- **Gives:** Current observations at JFK, LaGuardia and Newark
- **Key:** none
- **Documentation:** <https://aviationweather.gov/data/api/>
- **Example request:** <https://aviationweather.gov/api/data/metar?ids=KJFK,KLGA,KEWR&format=json>
- **Checked:** ok (2026-11-30)

### National Weather Service

- **Gives:** Forecasts and grid points
- **Key:** none
- **Documentation:** <https://www.weather.gov/documentation/services-web-api>
- **Example request:** <https://api.weather.gov/points/40.7128,-74.0060>
- **Checked:** ok (2026-11-30)
- **Notes:** Send a User-Agent naming your app.

### National Weather Service alerts

- **Gives:** Active weather alerts for New York State
- **Key:** none
- **Documentation:** <https://www.weather.gov/documentation/services-web-api>
- **Example request:** <https://api.weather.gov/alerts/active?area=NY>
- **Checked:** ok (2026-11-30)

### NOAA flood thresholds (The Battery)

- **Gives:** Official flood levels for the harbor gauge
- **Key:** none
- **Documentation:** <https://api.tidesandcurrents.noaa.gov/mdapi/prod/>
- **Example request:** <https://api.tidesandcurrents.noaa.gov/mdapi/prod/webapi/stations/8518750/floodlevels.json>
- **Checked:** ok (2026-11-30)

### NOAA tides (The Battery)

- **Gives:** Water level at the harbor
- **Key:** none
- **Documentation:** <https://api.tidesandcurrents.noaa.gov/api/prod/>
- **Example request:** <https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?station=8518750&product=water_level&date=latest&datum=MLLW&units=english&time_zone=lst_ldt&format=json>
- **Checked:** ok (2026-11-30)

### Open-Meteo

- **Gives:** Hourly forecast without a key
- **Key:** none
- **Documentation:** <https://open-meteo.com/en/docs>
- **Example request:** <https://api.open-meteo.com/v1/forecast?latitude=40.71&longitude=-74.01&hourly=temperature_2m&forecast_days=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Free tier is for non-commercial use.

### Open-Meteo Marine

- **Gives:** Waves and sea temperature
- **Key:** none
- **Documentation:** <https://open-meteo.com/en/docs/marine-weather-api>
- **Example request:** <https://marine-api.open-meteo.com/v1/marine?latitude=40.57&longitude=-73.98&hourly=wave_height&forecast_days=1>
- **Checked:** ok (2026-11-30)
- **Notes:** Free tier is for non-commercial use.

### OpenWeather

- **Gives:** Weather and forecasts
- **Key:** free key
- **Documentation:** <https://openweathermap.org/api>
- **Checked:** needs key, not checked
- **Notes:** Terms not reviewed.

### Sunrise and sunset times

- **Gives:** Daylight times for a point
- **Key:** none
- **Documentation:** <https://sunrise-sunset.org/api>
- **Example request:** <https://api.sunrise-sunset.org/json?lat=40.7&lng=-74&formatted=0>
- **Checked:** ok (2026-11-30)
- **Notes:** Attribution requested.

### USGS water data

- **Gives:** Stream and water gauge readings
- **Key:** none
- **Documentation:** <https://waterservices.usgs.gov/>
- **Example request:** <https://waterservices.usgs.gov/nwis/iv/?format=json&bBox=-74.3,40.4,-73.7,41.0&parameterCd=00065>
- **Checked:** ok (2026-11-30)
- **Notes:** USGS is moving to newer APIs; read their notices.

### Windy Point Forecast API

- **Gives:** Weather forecast for a point
- **Key:** free key
- **Documentation:** <https://api.windy.com/point-forecast/docs>
- **Checked:** needs key, not checked
- **Notes:** Terms not reviewed.

## Tools and community projects

- [sodapy](https://github.com/xmunoz/sodapy): Python client for Socrata datasets
- [nycOpenData for R](https://github.com/ropensci/nycOpenData): R package for city data
- [DuckDB-Wasm](https://github.com/duckdb/duckdb-wasm): SQL over large files in the browser
- [MapLibre](https://maplibre.org/): Open map drawing library
- [OpenFreeMap](https://openfreemap.org/): Free base map tiles
- [nyc-open-data-monitor](https://github.com/palewire/nyc-open-data-monitor): Tracks new and changed city datasets (last scrape was months old)
- [nyc_open_data warehouse](https://github.com/dgonzdev/nyc_open_data): Copies city datasets into a database
- [labs-streets](https://github.com/NYCPlanning/labs-streets): City Planning street map project
- [OneMTA](https://github.com/KatsuteDev/OneMTA): Java wrapper for MTA bus and subway data
- [SubwayCrowds](https://github.com/tsdataclinic/SubwayCrowds): Estimates subway crowding (little recent activity)
- [Train Jazz](https://trainjazz.com/): Turns live subway movement into music
- [Living Lots NYC](https://livinglotsnyc.org/): Vacant lots and how to use them
- [NYC Crash Mapper](https://crashmapper.org/): Map of traffic crashes
