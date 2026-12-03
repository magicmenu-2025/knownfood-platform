// Generated from the JSON Schema. Run make codegen to update.

export type CteType =
  | "HARVESTING"
  | "COOLING"
  | "INITIAL_PACKING"
  | "FIRST_LAND_BASED_RECEIVING"
  | "SHIPPING"
  | "RECEIVING"
  | "TRANSFORMATION";
export type SiUnit = "g" | "ml" | "each";

export interface TraceabilityEventV1 {
  event_id: string;
  event_type: CteType;
  event_time: string;
  product_sku_uri: string;
  traceability_lot_code: string;
  tlc_source: Location;
  event_location: Location;
  seller_id: string;
  fulfillment_carrier_id: string;
  kdes: KeyDataElements;
  custody_temp_c?: number;
  librekitchen_run_graph_id?: string;
  reference_documents: ReferenceDocument[];
  immediate_previous_source?: Location;
  immediate_subsequent_recipient?: Location;
  /**
   * @minItems 1
   */
  transformation_inputs?: [TransformationInput, ...TransformationInput[]];
  epcis_metadata: EpcisMetadata;
  epcis_document_jsonld?: EpcisDocument;
  proof_hash_sha256: string;
}
export interface Location {
  location_id: string;
  name: string;
  gln?: string;
  uri: string;
  street_address?: string;
  city?: string;
  region_code?: string;
  postal_code?: string;
  country_code?: string;
  phone_e164?: string;
}
export interface KeyDataElements {
  product_description: string;
  quantity: number;
  unit_of_measure: SiUnit;
  commodity?: string;
  variety?: string;
  farm_location?: Location;
  harvest_area?: string;
  harvest_date?: string;
  cooling_location?: Location;
  cooling_date?: string;
  harvester_business?: string;
  harvester_phone_e164?: string;
  landing_location?: Location;
  date_of_landing?: string;
}
export interface ReferenceDocument {
  document_type: "BILL_OF_LADING" | "ASN" | "INVOICE" | "LOT_RECORD" | "OTHER";
  document_number: string;
  document_uri?: string;
  sha256?: string;
}
export interface TransformationInput {
  traceability_lot_code: string;
  product_sku_uri: string;
  quantity: number;
  unit_of_measure: SiUnit;
  tlc_source: Location;
}
export interface EpcisMetadata {
  epcis_version: "2.0";
  event_id_uri: string;
  biz_step_uri: string;
  disposition_uri?: string;
  read_point_uri?: string;
}
export interface EpcisDocument {
  "@context": "https://ref.gs1.org/standards/epcis/epcis-context.jsonld";
  type: "EPCISDocument";
  schemaVersion: "2.0";
  creationDate: string;
  epcisBody: EpcisBody;
}
export interface EpcisBody {
  /**
   * @minItems 1
   */
  eventList: [EpcisEvent, ...EpcisEvent[]];
}
export interface EpcisEvent {
  type: "ObjectEvent" | "TransformationEvent";
  eventTime: string;
  eventTimeZoneOffset: string;
  eventID?: string;
  bizStep?: string;
  disposition?: string;
  action?: "ADD" | "OBSERVE" | "DELETE";
  epcList?: string[];
  inputEPCList?: string[];
  outputEPCList?: string[];
  bizLocation?: EpcisLocation;
  readPoint?: EpcisLocation;
  quantityList?: EpcisQuantity[];
  inputQuantityList?: EpcisQuantity[];
  outputQuantityList?: EpcisQuantity[];
}
export interface EpcisLocation {
  id: string;
}
export interface EpcisQuantity {
  epcClass: string;
  quantity: number;
  uom?: string;
}
