/* Read-only plate view for the existing Q17 plannedFoods and plateTotal elements.
 * No storage, treatment output, network calls or navigation. */
(function(root){
  "use strict";
  function renderPlate(doc, projection, input){
    const list=doc.getElementById("plannedFoods"), total=doc.getElementById("plateTotal");
    if(!list||!total)throw Error("Q17_PLATE_VIEW_MISSING");
    list.replaceChildren();
    total.textContent="Не рассчитано";
    const node=(tag,value,cls)=>{const el=doc.createElement(tag);
      if(value!==undefined)el.textContent=value;
      if(cls)el.className=cls;
      return el;
    };
    try{
      const view=projection.projectInput(input);
      const frag=doc.createDocumentFragment();
      if(!view.rows.length)frag.append(node("p","Тарелка пуста","hint"));
      for(const row of view.rows){
        const entry=node("div",undefined,"foodedit");
        const field=(label,value)=>{const el=node("label",label);
          el.append(node("span",value));entry.append(el);};
        field("Продукт",row.name??"Неизвестный продукт");
        field("Количество",row.amount===null?"Не указано":String(row.amount)+(row.unit?" "+row.unit:" (единица неизвестна)"));
        field("Источник",row.resolution==="MANUAL_TOTALS_ONLY"?"Введено вручную":
          row.resolution==="UNRESOLVED_REFERENCE"?"Справочник: нет данных":"Справочник Q04");
        frag.append(entry);
      }
      list.append(frag);
      return {ok:true,rows:view.rows.length,unresolved:view.unresolvedCount};
    }catch(error){
      list.replaceChildren(node("p","Данные тарелки недоступны","hint"));
      return {ok:false,rows:0};
    }
  }
  const api=Object.freeze({renderPlate});
  if(typeof module==="object"&&module.exports)module.exports=api;else root.GFQ17PlateView=api;
})(globalThis);
