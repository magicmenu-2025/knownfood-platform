// These imports pair the reader with the exact JSON files offered for download.
import KAS_000 from "../../public/specifications/stack1/KAS-000.json";
import KAS_001 from "../../public/specifications/stack1/KAS-001.json";
import KCC from "../../public/specifications/stack1/KCC.json";
import KFA from "../../public/specifications/stack1/KFA.json";
import KFS_1200_0001 from "../../public/specifications/stack1/KFS-1200-0001.json";
import KFS_1200 from "../../public/specifications/stack1/KFS-1200.json";
import KFS_1300_0001 from "../../public/specifications/stack1/KFS-1300-0001.json";
import KFS_1300 from "../../public/specifications/stack1/KFS-1300.json";
import KFS_1400_0001 from "../../public/specifications/stack1/KFS-1400-0001.json";
import KFS_1400 from "../../public/specifications/stack1/KFS-1400.json";
import KFS_1500_0001 from "../../public/specifications/stack1/KFS-1500-0001.json";
import KFS_1500 from "../../public/specifications/stack1/KFS-1500.json";
import KFS_2100_0001 from "../../public/specifications/stack1/KFS-2100-0001.json";
import KFS_2100 from "../../public/specifications/stack1/KFS-2100.json";
import KFS_2110_0001 from "../../public/specifications/stack1/KFS-2110-0001.json";
import KFS_2110 from "../../public/specifications/stack1/KFS-2110.json";
import KFS_3100_0001 from "../../public/specifications/stack1/KFS-3100-0001.json";
import KFS_3100_0002 from "../../public/specifications/stack1/KFS-3100-0002.json";
import KFS_3100 from "../../public/specifications/stack1/KFS-3100.json";
import KFS_3110_0001 from "../../public/specifications/stack1/KFS-3110-0001.json";
import KFS_3110 from "../../public/specifications/stack1/KFS-3110.json";
import KFS_3200_0001 from "../../public/specifications/stack1/KFS-3200-0001.json";
import KFS_3200 from "../../public/specifications/stack1/KFS-3200.json";
import KFS_4200_0001 from "../../public/specifications/stack1/KFS-4200-0001.json";
import KFS_4200 from "../../public/specifications/stack1/KFS-4200.json";
import KFS_5200_0001 from "../../public/specifications/stack1/KFS-5200-0001.json";
import KFS_5200 from "../../public/specifications/stack1/KFS-5200.json";
import KFS_5210_0001 from "../../public/specifications/stack1/KFS-5210-0001.json";
import KFS_5210 from "../../public/specifications/stack1/KFS-5210.json";
import KHB from "../../public/specifications/stack1/KHB.json";
import KKQ_102 from "../../public/specifications/stack1/KKQ-102.json";
import KKQ_210 from "../../public/specifications/stack1/KKQ-210.json";
import KKQ_301 from "../../public/specifications/stack1/KKQ-301.json";
import KKQ_410 from "../../public/specifications/stack1/KKQ-410.json";
import KKQ_620 from "../../public/specifications/stack1/KKQ-620.json";
import KNC from "../../public/specifications/stack1/KNC.json";
import KPS_102 from "../../public/specifications/stack1/KPS-102.json";
import KPS_103 from "../../public/specifications/stack1/KPS-103.json";
import KPS_210 from "../../public/specifications/stack1/KPS-210.json";
import KPS_301 from "../../public/specifications/stack1/KPS-301.json";
import KPS_410 from "../../public/specifications/stack1/KPS-410.json";
import KPS_620 from "../../public/specifications/stack1/KPS-620.json";
import KPS_621 from "../../public/specifications/stack1/KPS-621.json";
import KQD from "../../public/specifications/stack1/KQD.json";
import KQM from "../../public/specifications/stack1/KQM.json";
import KQP from "../../public/specifications/stack1/KQP.json";
import KTM_001 from "../../public/specifications/stack1/KTM-001.json";
import KTM_002 from "../../public/specifications/stack1/KTM-002.json";
import KTM_003 from "../../public/specifications/stack1/KTM-003.json";
import KTM_042 from "../../public/specifications/stack1/KTM-042.json";
import KTM_700 from "../../public/specifications/stack1/KTM-700.json";
import cost_1200 from "../../public/specifications/stack1/cost-1200.json";
import cost_1300 from "../../public/specifications/stack1/cost-1300.json";
import cost_1400 from "../../public/specifications/stack1/cost-1400.json";
import cost_1500 from "../../public/specifications/stack1/cost-1500.json";
import cost_2100 from "../../public/specifications/stack1/cost-2100.json";
import cost_2110 from "../../public/specifications/stack1/cost-2110.json";
import cost_3100 from "../../public/specifications/stack1/cost-3100.json";
import cost_3110 from "../../public/specifications/stack1/cost-3110.json";
import cost_3200 from "../../public/specifications/stack1/cost-3200.json";
import cost_4200 from "../../public/specifications/stack1/cost-4200.json";
import cost_5200 from "../../public/specifications/stack1/cost-5200.json";
import cost_5210 from "../../public/specifications/stack1/cost-5210.json";
import recipe_apple from "../../public/specifications/stack1/recipe-apple.json";
import recipe_fries from "../../public/specifications/stack1/recipe-fries.json";
import recipe_p39 from "../../public/specifications/stack1/recipe-p39.json";
import recipe_tomato from "../../public/specifications/stack1/recipe-tomato.json";

const records = [
  KAS_000,
  KAS_001,
  KCC,
  KFA,
  KFS_1200_0001,
  KFS_1200,
  KFS_1300_0001,
  KFS_1300,
  KFS_1400_0001,
  KFS_1400,
  KFS_1500_0001,
  KFS_1500,
  KFS_2100_0001,
  KFS_2100,
  KFS_2110_0001,
  KFS_2110,
  KFS_3100_0001,
  KFS_3100_0002,
  KFS_3100,
  KFS_3110_0001,
  KFS_3110,
  KFS_3200_0001,
  KFS_3200,
  KFS_4200_0001,
  KFS_4200,
  KFS_5200_0001,
  KFS_5200,
  KFS_5210_0001,
  KFS_5210,
  KHB,
  KKQ_102,
  KKQ_210,
  KKQ_301,
  KKQ_410,
  KKQ_620,
  KNC,
  KPS_102,
  KPS_103,
  KPS_210,
  KPS_301,
  KPS_410,
  KPS_620,
  KPS_621,
  KQD,
  KQM,
  KQP,
  KTM_001,
  KTM_002,
  KTM_003,
  KTM_042,
  KTM_700,
  cost_1200,
  cost_1300,
  cost_1400,
  cost_1500,
  cost_2100,
  cost_2110,
  cost_3100,
  cost_3110,
  cost_3200,
  cost_4200,
  cost_5200,
  cost_5210,
  recipe_apple,
  recipe_fries,
  recipe_p39,
  recipe_tomato,
];
export default records;
