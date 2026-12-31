// Borrow the existing confirmation's lifecycle, focus and cancel behaviour.
// These amounts are computed by the caller. Rendering never spends money.
function confirmAtCounter(options, receipt) {
  if (document.getElementById("kotama-choice-dialog")) return Promise.resolve(false);
  const choice=kotamaAskChoice(options);
  const panel=document.getElementById("kotama-choice-dialog");
  if(!panel?.open)return choice;
  const {place,difference,account,key}=receipt;
  const amount=n=>n.toLocaleString("ja-JP")+" G";
  const part=(tag,cls,s)=>{
    const el=document.createElement(tag);el.className=cls;el.textContent=s;return el;
  };
  const original=panel.querySelector("#kotama-choice-message");
  const line=part("span","receipt-item",options.message);
  const vendor=part("span","receipt-owner",place==="inn"?"陽だまり荘":"よろず商会　星屑");
  const balance=part("span","receipt-balance","");
  balance.append(part("span","receipt-label","所持金"),part("span","receipt-current",amount(state.gold)),
    part("span","receipt-arrow","→"),part("strong","receipt-final",amount(state.gold+difference)));
  const selected=key&&[...document.querySelectorAll("#shop-items [data-product-key]")].find(tile=>tile.dataset.productKey===key);
  const src=selected&&[...selected.querySelectorAll(".shop-shelf-art img")].filter(i=>i.complete&&i.naturalWidth).at(-1);
  if(src){
    const picture=new Image();picture.alt="";picture.src=src.src;
    line.prepend(picture);
  }
  panel.dataset.receipt=place;
  panel.querySelector("h2").append(vendor);
  original.replaceChildren(line);
  if(account)original.append(part("span","receipt-account",account));
  original.append(balance);
  if(receipt.words)original.append(part("span","receipt-words",receipt.words));
  return choice;
}
