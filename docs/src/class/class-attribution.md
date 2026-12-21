### [Attribution](https://www.w3.org/ns/prov#Attribution) ### {#attribution}

**Class diagrams (new tab):** <a href="src/images/diagrams/v2.1.0/plantuml/classes/Attribution.svg" target="_blank" rel="noopener noreferrer">PlantUML</a> · <a href="src/images/diagrams/v2.1.0/mermaid/classes/Attribution.svg" target="_blank" rel="noopener noreferrer">Mermaid</a>

<table class="no-style">   
  <thead> 
    <tr> 
      <th>Class name</th> 
      <th>HealthDCAT-AP Definition</th> 
      <th>Usage Note</th> 
      <th>URI</th> 
    </tr> 
  </thead> 
  <tbody> 
    <tr> 
      <td>Attribution</td> 
      <td>Attribution is the ascribing of an entity to an agent.</td> 
      <td>This class is instantiated by the property "qualified attribution" ([`prov:qualifiedAttribution`](http://www.w3.org/ns/prov#qualifiedAttribution)) in other classes. Use this class to describe any Agent (other than publisher or creator) that has some form of responsibility for the resource. Within the class, this Agent is described with an instance of [`foaf:Agent`](http://xmlns.com/foaf/0.1/Agent), and the role, when provided, is chosen from a controlled vocabulary. This class can be used to indicate the funding agent that provided funding for the dataset.</td>
      <td>prov:Attribution</td> 
    </tr> 
  </tbody> 
</table>

