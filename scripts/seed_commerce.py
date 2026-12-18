"""Add product and history fixtures without overwriting prior data or credentials."""
import sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sqlalchemy import select
from apps.api.app.db import engine,users,orders as source_orders,imports
from apps.api.app.commerce_db import stores,categories,products,offers,shop_orders,order_lines,order_events,refunds,business_profiles
from apps.api.app.auth import uid,now,password_hash
from apps.api.app.protocol import digest

CATALOG=[
('eshop','e-lamp','e-home','Đèn bàn Mây','Ánh sáng ấm cho một góc đọc sách bình yên. Chụp vải linen, chân gỗ sồi, công tắc dây. Cao 38 cm; bóng LED ấm 5W đi kèm.','lamp',690000,24,True),
('eshop','e-tote','e-everyday','Túi vải Một Ngày','Một chiếc túi đi cùng nhịp sống thường nhật. Canvas cotton dày 16oz, ngăn nhỏ bên trong, quai đeo vai. Kích thước 38 × 34 cm.','tote',295000,40,True),
('eshop','e-bottle','e-everyday','Bình giữ nhiệt Sớm','Giữ nhịp sống chậm bằng một ngụm trà ấm. Inox 304 hai lớp, nắp kín, dung tích 500 ml. Giữ nóng khoảng 6 giờ trong điều kiện phòng.','bottle',390000,35,True),
('eshop','e-desk','e-work','Kệ bàn Gọn','Sắp xếp lại khoảng trống, tìm lại sự tập trung. Gỗ cao su hoàn thiện dầu tự nhiên, rộng 52 cm, lắp ráp đơn giản.','desk',1250000,12,True),
('eshop','e-journal','e-work','Sổ tay Khoảng Trắng','120 trang giấy định lượng 100 gsm cho những ý tưởng nhỏ. Bìa vải, khổ A5, ruột chấm nhẹ; sản phẩm không kèm bút.','journal',185000,60,False),
('eshop','e-set','e-home','Bộ góc đọc An Nhiên','Bộ nội thất mô phỏng gồm ghế gỗ, bàn trà và đèn đọc. Gỗ sồi, vải màu tự nhiên; thông tin kích thước được xác nhận trước giao hàng COD mô phỏng.','chair',13000000,4,False),
('store','p-ceramics','p-kitchen','Bộ tách Gốm Mộc','Hai tách gốm tráng men mờ, tạo hình thủ công. Dung tích mỗi tách 250 ml; có thể có khác biệt nhỏ trong sắc men.','ceramics',590000,30,True),
('store','p-diffuser','p-care','Hương phòng Rừng','Hương gỗ dịu và lá xanh cho không gian nhỏ. Lọ thủy tinh 100 ml cùng que khuếch tán; tránh xa trẻ em và nguồn nhiệt.','diffuser',420000,25,True),
('store','p-linen','p-green','Khăn linen Nắng','Vải linen mềm dần sau mỗi lần giặt. Khổ 130 × 170 cm, dùng làm khăn phủ hoặc tấm trải bàn. Giặt nhẹ dưới 30°C.','linen',890000,18,True),
('store','p-tea','p-kitchen','Trà Shan Bình Minh','Hộp trà mô phỏng 100 g, vị trà đậm dịu. Bảo quản kín nơi khô ráo; bao bì và nội dung phục vụ thực nghiệm mua sắm.','tea',365000,45,True),
('store','p-care','p-care','Bộ chăm sóc Dịu','Bộ xà phòng thực vật và khăn mặt cotton phục vụ catalog mô phỏng. Hương dịu, đóng gói giấy. Không có tuyên bố điều trị.','care',480000,28,False),
('store','p-basket','p-green','Giỏ đan Lá','Giỏ cói đan thủ công với hai quai mềm. Đường kính 30 cm, thích hợp lưu trữ đồ khô trong nhà; tránh ngâm nước.','basket',650000,20,False)]
def seed_commerce():
    at=now()
    with engine.begin() as c:
        for id,slug,name,desc in [('eshop','eshop','Kín Atelier','Đồ dùng có chủ đích. Những điều nhỏ làm nên một không gian sống dễ chịu.'),('store','partner','Lá Living','Chọn điều lành cho nhà. Cửa hàng đối tác với catalog và giao dịch riêng.')]:
            if not c.execute(select(stores.c.id).where(stores.c.id==id)).first():c.execute(stores.insert().values(id=id,slug=slug,name=name,description=desc))
        for id,sid,name in [('e-home','eshop','Không gian sống'),('e-everyday','eshop','Mang theo mỗi ngày'),('e-work','eshop','Góc làm việc'),('p-kitchen','store','Bếp & bàn ăn'),('p-care','store','Chăm sóc bản thân'),('p-green','store','Sống xanh')]:
            if not c.execute(select(categories.c.id).where(categories.c.id==id)).first():c.execute(categories.insert().values(id=id,store_id=sid,name=name))
        for sid,id,cat,name,desc,image,price,stock,featured in CATALOG:
            if not c.execute(select(products.c.id).where(products.c.id==id)).first():c.execute(products.insert().values(id=id,store_id=sid,category_id=cat,name=name,description=desc,image='/products/'+image+'.svg',price=price,stock=stock,active=True,featured=featured,version=1))
        for id,title,policy,percent,minorder,maximum,cat in [('gold-living','Đặc quyền Gold · giảm 10%','gold',10,500000,200000,None),('platinum-living','Platinum · nâng niu không gian sống','platinum',15,1000000,500000,'p-green')]:
            if not c.execute(select(offers.c.id).where(offers.c.id==id)).first():c.execute(offers.insert().values(id=id,store_id='store',title=title,policy_id=policy,percent=percent,min_order=minorder,max_discount=maximum,category_id=cat,starts_at=at-86400,ends_at=at+365*86400,active=True,version=1))
        if not c.execute(select(users.c.id).where(users.c.id=='shopper')).first():c.execute(users.insert().values(id='shopper',email='shopper@demo.local',password_hash=password_hash(os.environ['DEMO_PASSWORD']),role='CUSTOMER',org='shopper',business_id=None,disabled=False))
        batch='commerce-history-v1'
        if not c.execute(select(imports.c.id).where(imports.c.id==batch)).first():c.execute(imports.insert().values(id=batch,issuer_id='eshop',actor_id='eshop',file_digest=digest({'fixture':'commerce-history/v1'}),state='VALIDATED',created_at=at))
        for id,owner,amount,age in [('shopper-history','shopper',4800000,35),('customer-outside-window','customer',2000000,550)]:
            if not c.execute(select(source_orders.c.id).where(source_orders.c.id==id)).first():c.execute(source_orders.insert().values(id=id,issuer_id='eshop',owner_id=owner,source_order_id=uid(),batch_id=batch,created_at=at-age*86400,payload={'goods_vnd':amount,'shipping_vnd':30000,'status':'completed','test':False,'refunds':[],'origin':'SEED'}))
        # Reflect already-existing source history without adding it a second time to spending.
        for row in c.execute(select(source_orders).where(source_orders.c.issuer_id=='eshop',source_orders.c.owner_id.in_(['customer','customer-low','shopper']))).mappings():
            oid='history-'+row['id'];payload=row['payload']
            if c.execute(select(shop_orders.c.id).where(shop_orders.c.id==oid)).first():continue
            amount=payload['goods_vnd'];shipping=payload.get('shipping_vnd',30000);rs=payload.get('refunds',[])
            c.execute(shop_orders.insert().values(id=oid,store_id='eshop',user_id=row['owner_id'],idempotency_key=oid,state='COMPLETED',address={'recipient':'Khách mô phỏng','phone':'0900000000','street':'Địa chỉ lịch sử mô phỏng','ward':'Phường minh họa','city':'TP. Hồ Chí Minh'},subtotal=amount,shipping=shipping,discount=0,total=amount+shipping,refunded=sum(r['amount'] for r in rs),restocked=False,origin='SEED',source_id=row['source_order_id'],created_at=row['created_at'],updated_at=row['created_at']+86400))
            c.execute(order_lines.insert().values(id=uid(),order_id=oid,product_id='e-set',name='Đơn lịch sử mô phỏng · đồ dùng gia đình',image='/products/chair.svg',quantity=1,unit_price=amount))
            c.execute(order_events.insert().values(id=uid(),order_id=oid,actor_id='eshop',state='COMPLETED',note='Lịch sử seed; không trừ tồn kho hiện tại.',at=row['created_at']+86400))
            for r in rs:
                if r['amount']>0:c.execute(refunds.insert().values(id=uid(),order_id=oid,idempotency_key=uid(),amount=r['amount'],restock=False,actor_id='eshop',reason='Hoàn tiền trong lịch sử mô phỏng',at=r['at']))
        if not c.execute(select(business_profiles.c.business_id).where(business_profiles.c.business_id=='business-demo')).first():c.execute(business_profiles.insert().values(business_id='business-demo',name='Công ty Mộc An',industry='Đồ dùng gia đình & thương mại',contact='business@demo.local',description='Doanh nghiệp mô phỏng kinh doanh đồ dùng gia đình, đề nghị hợp tác phân phối với đối tác.'))
    print('Commerce catalog, offers and labelled history added; existing data preserved.')
if __name__=='__main__':seed_commerce()
