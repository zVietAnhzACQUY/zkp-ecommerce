import React from 'react';
import {money} from '../../web/src/product/api';
import {dateTime, orgName, type Directory, type Policy} from './directory';
import {Badge, Listing} from './ui';

const states:Record<string,string> = {
  ACTIVE:'Đang sử dụng', PAUSED:'Tạm dừng', RETIRED:'Đã ngừng', COMPROMISED:'Đã lộ',
};
const circuits:Record<string,string> = {
  loyalty_combined_v2:'Điều kiện ưu đãi kết hợp', business_reconciled_v2:'Điều kiện vận hành đã đối soát',
  loyalty_threshold_v1:'Ngưỡng chi tiêu', business_operations_v1:'Điều kiện vận hành',
};
const policies:Record<string,string> = {
  'loyalty-combined-5m-10-5-v2':'Ưu đãi tại Lumi Home', gold:'Thành viên Gold', platinum:'Thành viên Platinum',
  'operations-95-3':'Vận hành doanh nghiệp', 'operations-reconciled-95-3-v2':'Vận hành đã đối soát',
};
function conditions(row:Policy) {
  const p = row.parameters;
  const items: string[] = [];
  if (p.minimum_spending!=null) items.push('Chi tiêu từ '+money(p.minimum_spending));
  if (p.minimum_completed_orders!=null) items.push('hoàn tất từ '+p.minimum_completed_orders+' đơn');
  if (p.delivery_min_bps!=null) items.push('giao thành công từ '+p.delivery_min_bps/100+'%');
  const max = p.maximum_cancellation_bps ?? p.cancel_max_bps;
  if (max!=null) items.push('hủy trước bàn giao tối đa '+max/100+'%');
  if (p.min_total!=null) items.push('từ '+p.min_total+' đơn hợp lệ');
  if (p.min_shipped!=null) items.push('từ '+p.min_shipped+' đơn bàn giao');
  return items.join(', ') || '—';
}
function state(id:string) {
  return <Badge tone={id==='ACTIVE'?'green':id==='COMPROMISED'?'orange':'neutral'}>{states[id]??id}</Badge>;
}
export function Keys({data}: {data:Directory}) {
  const issuers = new Map(data.orgs.map(o=>[o.id,orgName(o)]));
  return <Listing rows={data.keys} hint="Tìm đơn vị phát hành hoặc mã khóa"
    search={r=>[r.id,r.issuer_id,r.schema_id,issuers.get(r.issuer_id)].join(' ')}
    filters={[{key:'state',label:'Tất cả trạng thái',choices:{ACTIVE:states.ACTIVE,RETIRED:states.RETIRED,COMPROMISED:states.COMPROMISED},value:r=>r.state}]}
    columns={[
      ['Đơn vị phát hành',r=><strong>{issuers.get(r.issuer_id)??r.issuer_id}</strong>],
      ['Mã khóa',r=><code>{r.id}</code>],['Lược đồ',r=>r.schema_id],
      ['Trạng thái đăng ký',r=>state(r.state)], ['Hiệu lực đến',r=>dateTime(r.valid_to)],
    ]}/>;
}
export function Policies({data}:{data:Directory}) {
  return <Listing rows={data.policies} hint="Tìm tên hoặc mã chính sách"
    search={r=>[policies[r.id],r.id,conditions(r)].join(' ')}
    filters={[{key:'scenario',label:'Tất cả đối tượng',choices:{loyalty:'Khách hàng',business:'Doanh nghiệp'},value:r=>r.scenario}]}
    columns={[
      ['Chính sách',r=><><strong>{policies[r.id]??r.id}</strong><small>{r.id}</small></>],
      ['Phiên bản',r=>r.version],['Điều kiện',conditions],
      ['Trạng thái',r=><Badge tone={r.enabled?'green':'neutral'}>{r.enabled?'Đã bật':'Đã tắt'}</Badge>],
    ]}/>;
}
export function Circuits({data}:{data:Directory}) {
  return <Listing rows={data.circuits} hint="Tìm tên hoặc mã bộ xác minh"
    search={r=>[circuits[r.id],r.id].join(' ')}
    filters={[{key:'state',label:'Tất cả trạng thái',choices:{ACTIVE:states.ACTIVE,PAUSED:states.PAUSED},value:r=>r.state}]}
    columns={[
      ['Bộ xác minh',r=><><strong>{circuits[r.id]??r.id}</strong><small>{r.id}</small></>],
      ['Phiên bản',r=>r.version],['Số ràng buộc',r=>r.constraints?.toLocaleString('vi-VN')??'—'],
      ['Trạng thái',r=>state(r.state)],
      ['Tệp manifest',r=><Badge tone={r.integrity==='MATCH'?'green':'orange'}>{r.integrity==='MATCH'?'Khớp':'Không khớp'}</Badge>],
    ]}/>;
}
