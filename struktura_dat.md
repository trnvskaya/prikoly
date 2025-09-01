## Přehled hlavních složek

Celá struktura dat se skládá ze **2 hlavních složek**:
- **cermat - maturity**
- **cermat - příjímačky**

---

## CERMAT - Příjímačky

### Základní struktura podle let (2017 - 2025)

Každý rok obsahuje **3 podslož­ky podle délky studia**:
- **4leté** (střední školy)
- **6leté** (gymnázia)
- **8leté** (gymnázia)

### Speciální data pro roky 2024-2025

Pro roky **2024** a **2025** jsou k dispozici dodatečná **data o přihláškách**:
- **4 tabulky celkem**: 2 soubory pro každé ze 2 kol (1. kolo + 2. kolo) pro každý rok

### Struktura předmětových složek

V každé složce podle délky studia jsou **2 předmětové složky**:
- **cj** (český jazyk)
- **mat** (matematika)

**Obsah každé předmětové složky:**
- **1 Excel soubor s výsledky** obsahující **4 tabulky**:
  - 2 řádné termíny
  - 2 náhradní termíny
- **Páry zadání + klíč řešení** pro každý ze 4 termínů

### Datová struktura podle jednotlivých let

#### **2024-2025**: Rozšířená data
- **redizo** školy
- **kkov** (kategorie oboru vzdělání)
- **smo16** (kód obce)
- **kraj**
- Data pro **5 priorit** (ss1 až ss5)
- **Počet bodů** a **procentní úspěšnost**

#### **2017**: Základní data
- Pouze **odpovědi** (kx.y - úloha x, podúloha y)

#### **2018, 2020-2023**: Standardní struktura
- **gsp1_obor**, **gsp2_obor** (gymnázium - 1. a 2. priorita)
- **ss1_obor**, **ss2_obor** (střední škola - 1. a 2. priorita)
- **Zadání** (kx.y) a **body za zadání** (bx.y)

#### **2019**: Specifická struktura
- **smo16_gsp1**, **smo16_gsp2** (kód obce + gymnázium)
- **smo16_ss1**, **smo16_ss2** (kód obce + střední škola)
- **Zadání** (kx.y) a **body za zadání** (bx.y)

---

## CERMAT - Maturity

### Základní struktura podle let (2017 - 2025)

Každý rok obsahuje **2 předmětové složky**:
- **cj** (český jazyk)
- **mat** (matematika)

### Termíny konání

Maturita se koná **2× ročně**:
- **Jaro**
- **Podzim**

**Obsah každé předmětové složky:**
- **2 Excel tabulky** (pro jarní a podzimní termín)
- **4 PDF soubory**: 2 páry zadání + klíč odpovědí

### Datová struktura v tabulkách

**Základní sloupce (všechny roky):**
- **projekt_nazev**
- **zkouska**
- **smo16**, **smo16_nazev** (kód a název obce)
- **prvomaturant** (označení prvního pokusu)
- **termin**
- **zkouska_povinna**

**Odpovědi a body:**
- **2017-2022**: **ox.y** a **bx.y**
- **2023-2025**: **kx.y** a **bx.y**

**Rozšířená data (2024-2025):**
- **dt_body** (didaktický test - body)
- **dk_skore** (didaktický test - skóre)

### Matematika+ (rozšířená matematika)

**Roky 2021-2025:**
- Dodatečné soubory pro **matematiku+**
- **1 termín** místo dvou standardních

**Rok 2021 - speciální případ:**
- **3. mimořádný termín** (navíc k jarnímu a podzimnímu)
- Včetně dat o rozšířené matematice
