import { collection, onSnapshot, orderBy, query, where } from "firebase/firestore";
import { useEffect, useState } from "react";
import { db } from "../lib/firebase";
import { useAuth } from "../contexts/AuthContext";

export function useOrgCollection(collectionName, extraConstraints = []) {
  const { user } = useAuth();
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!user) {
      setData([]);
      setLoading(false);
      return;
    }

    const orgId = user?.reloadUserInfo?.customAttributes
      ? JSON.parse(user.reloadUserInfo.customAttributes).orgId
      : "demo-org";

    const q = query(
      collection(db, collectionName),
      where("orgId", "==", orgId),
      ...extraConstraints,
      orderBy("createdAt", "desc")
    );

    const unsub = onSnapshot(q, (snapshot) => {
      setData(snapshot.docs.map((doc) => ({ id: doc.id, ...doc.data() })));
      setLoading(false);
    });

    return unsub;
  }, [collectionName, extraConstraints, user]);

  return { data, loading };
}

